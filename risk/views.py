import json
import math
from typing import Any

from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .agent import create_brief
from .engine import score_application
from .models import AgentTask, Assessment, DecisionEvent
from .workflow import mark_task_done, run_agent, run_to_dict

REQUIRED = {
    "customer_name": str, "customer_reference": str, "checking_status": str,
    "duration_months": int, "credit_history": str, "purpose": str,
    "credit_amount": int, "savings": str, "employment_years": float,
    "installment_rate": int, "age_years": int, "existing_credits": int, "housing": str,
}
CHOICES = {
    "checking_status": {"overdrawn", "under_200", "above_200", "no_account"},
    "credit_history": {"critical", "delay", "existing_paid", "all_paid", "none"},
    "purpose": {"car", "home", "education", "business", "household", "other"},
    "savings": {"under_100", "100_500", "500_1000", "above_1000", "unknown"},
    "housing": {"rent", "own", "free"},
}

# Challenge 7: allowed range for every number, and maximum text length.
RANGES = {
    "duration_months": (3, 120), "credit_amount": (100, 1_000_000), "employment_years": (0, 60),
    "installment_rate": (1, 5), "age_years": (18, 100), "existing_credits": (0, 10),
}
MAX_LENGTH = {"customer_name": 120, "customer_reference": 80}
HUMAN_EVENTS = {"human_review_requested", "human_decision_recorded", "human_decline_recorded"}


def _parse_application(raw: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for field, kind in REQUIRED.items():
        if field not in raw:
            raise ValueError(f"Missing field: {field}")
        value = raw[field]
        if kind in (int, float):
            try:
                value = kind(value)
            except (TypeError, ValueError):
                kind_name = "a whole number" if kind is int else "a number"
                raise ValueError(f"{field} must be {kind_name}") from None
        elif kind is str:
            value = str(value).strip()
        if isinstance(value, str) and not value:
            raise ValueError(f"Empty field: {field}")
        result[field] = value
    for field, allowed in CHOICES.items():
        if result[field] not in allowed:
            raise ValueError(f"Invalid value for {field}")
    for field, (low, high) in RANGES.items():
        if not math.isfinite(result[field]) or not low <= result[field] <= high:
            raise ValueError(f"{field} must be between {low} and {high}")
    for field, limit in MAX_LENGTH.items():
        if len(result[field]) > limit:
            raise ValueError(f"{field} is longer than {limit} characters")
    return result


def dashboard(request):
    return render(request, "risk/dashboard.html")


@require_GET
def health(request):
    return JsonResponse({"status": "ok", "service": "mawdoo3at-django", "timestamp": timezone.now().isoformat()})


@require_GET
def recent_assessments(request):
    rows = Assessment.objects.all()[:8]
    return JsonResponse({"items": [{
        "id": item.id,
        "customer_name": item.customer_name,
        "customer_reference": item.customer_reference,
        "risk_score": item.risk_score,
        "probability_of_default": item.probability_of_default,
        "risk_band": item.risk_band,
        "decision": item.decision,
        "created_at": item.created_at.isoformat(),
    } for item in rows]})


@require_POST
def evaluate(request):
    try:
        application = _parse_application(json.loads(request.body))
        result = score_application(application).as_dict()
        assessment = Assessment.objects.create(
            customer_name=application["customer_name"],
            customer_reference=application["customer_reference"],
            application=application,
            risk_score=result["risk_score"],
            probability_of_default=result["probability_of_default"],
            risk_band=result["risk_band"],
            decision=result["decision"],
            model_version=result["model_version"],
        )
        DecisionEvent.objects.create(assessment=assessment, event_type="assessment_created", message=f"Model assessment created with {result['decision']} recommendation.")
        return JsonResponse({"id": assessment.id, "application": application, "result": result})
    except (ValueError, TypeError, json.JSONDecodeError) as error:
        return JsonResponse({"error": str(error)}, status=400)


@require_POST
def agent_brief(request):
    try:
        application = _parse_application(json.loads(request.body))
        result = score_application(application).as_dict()
        return JsonResponse({"result": result, "brief": create_brief(application, result)})
    except (ValueError, TypeError, json.JSONDecodeError) as error:
        return JsonResponse({"error": str(error)}, status=400)


@require_POST
def decision_event(request, assessment_id: int):
    try:
        payload = json.loads(request.body)
        assessment = Assessment.objects.get(pk=assessment_id)
        event_type, message = str(payload["event_type"]), str(payload["message"]).strip()
        if event_type not in HUMAN_EVENTS:
            raise ValueError("Unknown event type")
        if not message:
            raise ValueError("A message is required")
        event = DecisionEvent.objects.create(assessment=assessment, event_type=event_type, message=message[:1000])
        return JsonResponse({"success": True, "event": {"id": event.id, "event_type": event.event_type, "message": event.message}})
    except Assessment.DoesNotExist:
        return JsonResponse({"error": "Assessment not found"}, status=404)
    except KeyError as error:
        return JsonResponse({"error": f"Missing field: {error.args[0]}"}, status=400)
    except (ValueError, TypeError) as error:
        return JsonResponse({"error": str(error)}, status=400)


@require_POST
def agent_run(request, assessment_id: int):
    """Run the AI agent on a saved assessment: it checks, plans and creates tasks for the officer."""
    try:
        assessment = Assessment.objects.get(pk=assessment_id)
    except Assessment.DoesNotExist:
        return JsonResponse({"error": "Assessment not found"}, status=404)
    return JsonResponse(run_to_dict(run_agent(assessment)))


@require_POST
def agent_task_done(request, task_id: int):
    """The officer marks an agent task as done."""
    try:
        task = mark_task_done(AgentTask.objects.get(pk=task_id))
    except AgentTask.DoesNotExist:
        return JsonResponse({"error": "Task not found"}, status=404)
    return JsonResponse({"id": task.id, "status": task.status})
