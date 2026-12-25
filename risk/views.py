import json
import math
from typing import Any

from django.contrib.auth.decorators import login_not_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from .engine import load_weights, score_application
from .models import AgentTask, Assessment, DecisionEvent
from .texts import AR, t
from .workflow import mark_task_done, run_agent, run_to_dict

LABELS = {
    "customer_name": "Applicant name", "customer_reference": "Application reference", "checking_status": "Checking account",
    "credit_history": "Credit history", "savings": "Savings", "purpose": "Purpose", "housing": "Housing",
    "duration_months": "Duration in months", "credit_amount": "Requested amount", "employment_years": "Years in current job",
    "installment_rate": "Installment share of income", "existing_credits": "Current loans",
}
PAGE_SIZE = 50
MAX_LENGTH = {"customer_name": 120, "customer_reference": 80}
CHOICES = {
    "checking_status": {"overdrawn", "under_200", "above_200", "no_account"},
    "credit_history": {"critical", "delay", "existing_paid", "all_paid", "none"},
    "purpose": {"car", "home", "education", "business", "household", "other"},
    "savings": {"under_100", "100_500", "500_1000", "above_1000", "unknown"},
    "housing": {"rent", "own", "free"},
}
RANGES = {  # lowest and highest allowed value
    "duration_months": (3, 120), "credit_amount": (100, 1_000_000), "employment_years": (0, 60),
    "installment_rate": (1, 4), "existing_credits": (0, 10),
}
DECISIONS = {"human_decision_recorded": "approved", "human_decline_recorded": "declined"}
EVENTS = {
    "human_review_requested": "Asked for another review.",
    "human_decision_recorded": "Approved the loan.",
    "human_decline_recorded": "Declined the loan.",
}


def _parse_application(raw: Any) -> dict[str, Any]:
    """Check every field. Raises ValueError with a message for the officer."""
    if not isinstance(raw, dict):
        raise ValueError(t("The application data is not valid."))
    result: dict[str, Any] = {}
    for field, label in LABELS.items():
        def fail(message, **values):
            raise ValueError(t(message).format(field=t(label), **values))

        value = raw.get(field)
        if value is None or value == "":
            fail("{field} is required.")
        if field in RANGES:
            low, high = RANGES[field]
            try:
                number = math.nan if isinstance(value, bool) else float(value)
            except (TypeError, ValueError, OverflowError):
                number = math.nan
            if not math.isfinite(number):
                fail("{field} must be a number.")
            if field != "employment_years":
                if not number.is_integer():
                    fail("{field} must be a whole number.")
                number = int(number)
            if not low <= number <= high:
                fail("{field} must be between {low} and {high}.", low=low, high=f"{high:,}")
            result[field] = number
        elif not isinstance(value, str) or (field in CHOICES and value not in CHOICES[field]):
            fail("{field} is not valid.")
        else:
            result[field] = value.strip()
            if not result[field]:
                fail("{field} is required.")
            if any("\ud800" <= char <= "\udfff" for char in value):  # a broken character that cannot be saved
                fail("{field} is not valid.")
            if len(result[field]) > MAX_LENGTH.get(field, 999):
                fail("{field} is too long.")
    return result


def _error(message: str, status: int = 400) -> JsonResponse:
    return JsonResponse({"error": t(message)}, status=status)


def _decided(reference: str):
    """Assessments with this application reference that already have a final decision."""
    return Assessment.objects.filter(customer_reference__iexact=reference).exclude(officer_decision="")


def _summary(item: Assessment) -> dict:
    return {
        "id": item.id, "customer_name": item.customer_name, "customer_reference": item.customer_reference,
        "risk_score": item.risk_score, "risk_band": item.risk_band,
        "officer_decision": item.officer_decision, "created_at": item.created_at.isoformat(),
    }


def _full(item: Assessment) -> dict:
    """Everything the result panel needs, in the current language."""
    contributions = [{**c, "label": t(c["label"]), "explanation": t(c["explanation"])} for c in item.result.get("contributions", [])]
    run = item.agent_runs.first()
    return {
        **_summary(item), "application": item.application, "model_version": item.model_version, "contributions": contributions,
        "run": run_to_dict(run) if run else None,
        "log": [{"actor": e.actor, "text": t(EVENTS[e.event_type]), "created_at": e.created_at.isoformat()}
                for e in item.events.filter(event_type__in=EVENTS)],
    }


def dashboard(request):
    ar = (request.LANGUAGE_CODE or "").startswith("ar")
    return render(request, "risk/dashboard.html", {"texts": AR if ar else {}, "validation": load_weights()["validation"]})


@login_not_required
@require_GET
def health(request):
    Assessment.objects.exists()  # fails if the database is not reachable
    return JsonResponse({"status": "ok"})


@require_GET
def recent_assessments(request):
    """One page of assessments (newest first, optional search) and the totals for the overview page."""
    stats = Assessment.objects.aggregate(
        total=Count("id"), average_score=Avg("risk_score"), waiting=Count("id", filter=Q(officer_decision="")),
        low=Count("id", filter=Q(risk_band="low")), medium=Count("id", filter=Q(risk_band="medium")), high=Count("id", filter=Q(risk_band="high")))
    stats["average_score"] = round(stats["average_score"] or 0)
    query = request.GET.get("q", "").strip()
    items = Assessment.objects.order_by("-created_at", "-id")
    if query:
        items = items.filter(Q(customer_name__icontains=query) | Q(customer_reference__icontains=query))
    page = Paginator(items, PAGE_SIZE).get_page(request.GET.get("page"))
    return JsonResponse({"items": [_summary(item) for item in page], "stats": stats, "page": page.number, "pages": page.paginator.num_pages})


@require_POST
def evaluate(request):
    try:
        raw = json.loads(request.body)
    except (ValueError, RecursionError):
        return _error("The application data is not valid.")
    try:
        application = _parse_application(raw)
    except ValueError as error:
        return _error(str(error))
    if _decided(application["customer_reference"]).exists():
        return _error("This application already has a final decision.", 409)
    result = score_application(application)
    with transaction.atomic():
        assessment = Assessment.objects.create(
            customer_name=application["customer_name"], customer_reference=application["customer_reference"],
            application=application, result=result,
            **{key: result[key] for key in ("risk_score", "probability_of_default", "risk_band", "decision", "model_version")})
        DecisionEvent.objects.create(assessment=assessment, event_type="assessment_created", actor=request.user.get_username(),
                                     message=f"Score {result['risk_score']} ({result['risk_band']} risk).")
    return JsonResponse(_full(assessment))


@require_GET
def assessment_detail(request, assessment_id: int):
    assessment = Assessment.objects.filter(pk=assessment_id).first()
    return JsonResponse(_full(assessment)) if assessment else _error("Assessment not found.", 404)


@require_POST
def decision_event(request, assessment_id: int):
    """The officer asks for a review, approves or declines. The final decision is saved once."""
    try:
        event_type = json.loads(request.body)["event_type"]
    except (ValueError, KeyError, TypeError, RecursionError):
        event_type = None
    if not isinstance(event_type, str) or event_type not in EVENTS:
        return _error("Unknown decision.")
    assessment = Assessment.objects.filter(pk=assessment_id).first()
    if assessment is None:
        return _error("Assessment not found.", 404)
    with transaction.atomic():
        # update() changes the row only if there is no decision yet, so two officers cannot both decide
        open_case = Assessment.objects.filter(pk=assessment_id, officer_decision="")
        if not (open_case.update(officer_decision=DECISIONS[event_type]) if event_type in DECISIONS else open_case.exists()):
            return _error("This application already has a final decision.", 409)
        if event_type in DECISIONS and _decided(assessment.customer_reference).exclude(pk=assessment_id).exists():
            transaction.set_rollback(True)  # another assessment of the same application was decided
            return _error("This application already has a final decision.", 409)
        DecisionEvent.objects.create(assessment=assessment, event_type=event_type, actor=request.user.get_username(), message=EVENTS[event_type])
    assessment.refresh_from_db()
    return JsonResponse(_full(assessment))


@require_POST
def agent_run(request, assessment_id: int):
    """Run the AI agent on a saved assessment: it checks, plans and creates tasks for the officer."""
    assessment = Assessment.objects.filter(pk=assessment_id).first()
    if assessment is None:
        return _error("Assessment not found.", 404)
    return JsonResponse(run_to_dict(run_agent(assessment)))


@require_POST
def agent_task_done(request, task_id: int):
    """The officer marks an agent task as done."""
    task = AgentTask.objects.filter(pk=task_id).first()
    if task is None:
        return _error("Task not found.", 404)
    return JsonResponse({"id": task.id, "status": mark_task_done(task, request.user.get_username()).status})
