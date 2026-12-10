"""The AI agent workflow: observe -> check -> plan -> act -> report.

The agent can only use the tools in TOOLS. None of them approves or rejects a loan:
the final decision always stays with the loan officer.
"""
from __future__ import annotations

import json
import logging

from django.utils import timezone

from .agent import AGENT_FIELDS, DECISION_CLAIM, LLMUnavailable, call_llm, create_brief
from .data_source import DataSourceError, similar_loans
from .engine import score_application
from .models import AgentRun, AgentTask, Assessment, DecisionEvent

logger = logging.getLogger(__name__)

DOCUMENTS = (
    "income proof",
    "bank statements for the last 3 months",
    "employment letter",
    "explanation of past payment problems",
    "list of current loans",
)
TOOLS = {
    "request_documents": "Ask the customer for documents. Needs 'documents' (from the allowed list) and 'reason'.",
    "route_to_senior_review": "Send the case to a senior reviewer. Needs 'reason'.",
    "suggest_safer_terms": "Try a smaller amount or a shorter duration and suggest the safest option. Needs 'reason'.",
    "prepare_approval_checklist": "Prepare the standard checks before the officer approves. Needs 'reason'.",
}


# ---------------------------------------------------------------- step 2: check the application
def check_application(application: dict, result: dict, similar: dict | None) -> list[dict]:
    """Rules that find what needs attention. Each finding may lead to an action."""
    findings = []

    def add(code, text, tool, documents=()):
        findings.append({"code": code, "text": text, "tool": tool, "documents": list(documents)})

    band = result["risk_band"]
    if application["employment_years"] < 1:
        add("short_employment", "The customer has worked less than one year.", "request_documents", ["employment letter"])
    if application["installment_rate"] >= 4:
        add("high_installment", "The monthly payment is a large part of the income.", "request_documents", ["income proof"])
    if application["savings"] in ("under_100", "unknown") and application["credit_amount"] > 5000:
        add("low_savings", "Savings are low or unknown for a large loan.", "request_documents", ["bank statements for the last 3 months"])
    if application["credit_history"] in ("critical", "delay"):
        add("payment_problems", "The customer had payment problems before.", "request_documents", ["explanation of past payment problems"])
    if application["existing_credits"] >= 3:
        add("many_loans", "The customer already has three or more loans.", "request_documents", ["list of current loans"])
    if band == "high":
        add("high_risk", "The risk level is high.", "route_to_senior_review")
    elif band == "medium":
        add("medium_risk", "The risk level is medium.", "route_to_senior_review")
    if band in ("medium", "high"):
        add("terms", "A smaller loan or a shorter duration may lower the risk.", "suggest_safer_terms")
    if similar:
        rate = similar["not_repaid_rate"]
        if rate >= 0.40:
            add("similar_failed", f"{similar['not_repaid']} of {similar['compared_with']} similar past loans were not repaid.", "route_to_senior_review")
        if rate - result["probability_of_default"] >= 0.20:
            add("disagree", "Similar past loans failed more often than the score expects.", "route_to_senior_review")
        elif result["probability_of_default"] - rate >= 0.20:
            add("score_cautious", "Similar past loans failed less often than the score expects.", None)
    if band == "low" and not any(f["tool"] in ("request_documents", "route_to_senior_review") for f in findings):
        add("clear_case", "No problems were found.", "prepare_approval_checklist")
    return findings


# ---------------------------------------------------------------- step 3: plan
def _merge(actions: list[dict]) -> list[dict]:
    """One action per tool. Documents and reasons are combined."""
    merged: dict[str, dict] = {}
    for a in actions:
        m = merged.setdefault(a["tool"], {"tool": a["tool"], "documents": [], "reasons": []})
        m["documents"] += [d for d in a.get("documents", []) if d not in m["documents"]]
        if a.get("reason") and a["reason"] not in m["reasons"]:
            m["reasons"].append(a["reason"])
    return [{"tool": m["tool"], "documents": m["documents"], "reason": " ".join(m["reasons"])} for m in merged.values()]


def plan_with_rules(findings: list[dict]) -> list[dict]:
    return _merge([{"tool": f["tool"], "documents": f["documents"], "reason": f["text"]} for f in findings if f["tool"]])


def plan_with_llm(application: dict, result: dict, similar: dict | None, findings: list[dict]) -> list[dict]:
    """Ask the AI model to choose tools. Its answer is checked; anything not allowed is dropped."""
    prompt = {
        "application": {key: application[key] for key in AGENT_FIELDS},
        "score": {key: result[key] for key in ("risk_score", "risk_band", "probability_of_default")},
        "similar_past_loans": similar,
        "findings": [f["text"] for f in findings],
        "tools": TOOLS,
        "allowed_documents": DOCUMENTS,
    }
    content = call_llm([
        {"role": "system", "content": "You are a loan-processing agent. Choose the next steps by using only the given tools. "
                                      "You must never approve or reject a loan. Return JSON: "
                                      '{"actions": [{"tool": "...", "documents": ["..."], "reason": "..."}]}'},
        {"role": "user", "content": json.dumps(prompt)},
    ], max_tokens=500)
    start, end = content.find("{"), content.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in plan")
    actions = json.loads(content[start:end + 1]).get("actions")
    if not isinstance(actions, list):
        raise ValueError("plan has no list of actions")
    valid = []
    for a in actions[:6]:
        if not isinstance(a, dict) or a.get("tool") not in TOOLS:
            continue
        reason = a.get("reason")
        if not isinstance(reason, str) or not reason.strip() or DECISION_CLAIM.search(reason):
            continue
        documents = a.get("documents") or []
        documents = [d for d in documents if d in DOCUMENTS] if isinstance(documents, list) else []
        if a["tool"] == "request_documents" and not documents:
            continue
        valid.append({"tool": a["tool"], "documents": documents, "reason": reason.strip()[:300]})
    if not valid:
        raise ValueError("plan has no valid actions")
    return valid


def make_plan(application, result, similar, findings) -> tuple[list[dict], str, bool]:
    """Returns (actions, planner, llm_reachable). The rules plan is always kept as a safety floor."""
    rules = plan_with_rules(findings)
    try:
        llm = plan_with_llm(application, result, similar, findings)
    except LLMUnavailable as error:
        logger.info("Agent planned with rules: %s", error)
        return rules, "rules", False
    except Exception as error:  # a bad answer from the model
        logger.warning("Agent plan from the AI was refused: %s: %s", type(error).__name__, error)
        return rules, "rules", True
    return _merge(rules + llm), "ai + rules", True


# ---------------------------------------------------------------- step 4: act (the tools)
def suggest_safer_terms(application: dict, result: dict) -> str | None:
    amount, duration = application["credit_amount"], application["duration_months"]
    options = [
        ("a smaller amount", max(100, round(amount * 0.7 / 100) * 100), duration),
        ("a shorter duration", amount, max(6, duration - 12)),
        ("a smaller amount and a shorter duration", max(100, round(amount * 0.7 / 100) * 100), max(6, duration - 12)),
    ]
    best = None
    for name, new_amount, new_duration in options:
        new = score_application({**application, "credit_amount": new_amount, "duration_months": new_duration})
        if new.risk_score < result["risk_score"] and (best is None or new.risk_score < best[3]):
            best = (name, new_amount, new_duration, new.risk_score, new.risk_band)
    if best is None:
        return None  # nothing useful to suggest
    name, new_amount, new_duration, score, band = best
    return f"With {name} ({new_amount:,} for {new_duration} months) the score goes from {result['risk_score']} to {score} ({band} risk)."


def run_tool(action: dict, application: dict, result: dict) -> str | None:
    """Returns the task text for the officer, or None when the tool has nothing useful to add."""
    tool = action["tool"]
    if tool == "request_documents":
        return "Ask the customer for: " + ", ".join(action["documents"]) + "."
    if tool == "route_to_senior_review":
        return "Send this case to a senior reviewer before any decision."
    if tool == "suggest_safer_terms":
        return suggest_safer_terms(application, result)
    if tool == "prepare_approval_checklist":
        return "Before approval: check the ID, confirm the income, and confirm the bank account for the payment."
    raise ValueError(f"unknown tool {tool}")


# ---------------------------------------------------------------- the whole run
def run_agent(assessment: Assessment) -> AgentRun:
    application = assessment.application
    result = score_application(application).as_dict()
    steps = [{"title": "Read the application and the score",
              "detail": f"Score {result['risk_score']} ({result['risk_band']} risk), "
                        f"{result['probability_of_default'] * 100:.1f}% chance of non-payment."}]

    try:
        similar = similar_loans(application)
        steps.append({"title": "Compared with past loans",
                      "detail": f"{similar['not_repaid']} of {similar['compared_with']} similar past loans were not repaid "
                                f"({similar['not_repaid_rate'] * 100:.0f}%)."})
    except DataSourceError as error:
        similar = None
        steps.append({"title": "Compared with past loans", "detail": f"Skipped: {error}.", "problem": True})

    findings = check_application(application, result, similar)
    steps.append({"title": "Checked the application",
                  "detail": f"Found {len(findings)} point(s): " + " ".join(f["text"] for f in findings) if findings else "No points found."})

    actions, planner, llm_reachable = make_plan(application, result, similar, findings)
    steps.append({"title": "Planned the next steps",
                  "detail": f"Planned {len(actions)} step(s) with {'the AI model, checked by rules' if planner != 'rules' else 'rules'}."})

    run = AgentRun.objects.create(assessment=assessment, planner=planner, similar=similar or {}, steps=[], brief={})
    created = 0
    for action in actions:
        try:
            detail = run_tool(action, application, result)
        except Exception as error:  # one failed tool must not stop the others
            logger.warning("Agent tool %s failed: %s", action["tool"], error)
            steps.append({"title": f"Tool failed: {action['tool']}", "detail": str(error), "problem": True})
            continue
        if detail is None:
            steps.append({"title": "Tried a smaller loan and a shorter duration", "detail": "The score did not go down, so no task was created."})
            continue
        if AgentTask.objects.filter(assessment=assessment, tool=action["tool"], detail=detail, status="open").exists():
            continue
        AgentTask.objects.create(assessment=assessment, run=run, tool=action["tool"], detail=detail, reason=action["reason"])
        DecisionEvent.objects.create(assessment=assessment, event_type="agent_task_created", actor="ai-agent",
                                     message=f"{action['tool']}: {detail}")
        created += 1
    steps.append({"title": "Did the tasks", "detail": f"Created {created} task(s) for the officer. The agent did not approve or reject the loan."})

    brief = create_brief(application, result, use_llm=llm_reachable)
    steps.append({"title": "Wrote the summary", "detail": "Written by the AI model." if brief["generated_by"] == "llm" else "Written by our ready-summary rules."})

    run.steps, run.brief = steps, brief
    run.save(update_fields=["steps", "brief"])
    return run


def run_to_dict(run: AgentRun) -> dict:
    tasks = AgentTask.objects.filter(assessment=run.assessment).order_by("created_at", "id")
    return {
        "run_id": run.id,
        "planner": run.planner,
        "steps": run.steps,
        "similar": run.similar,
        "brief": run.brief,
        "tasks": [{"id": t.id, "tool": t.tool, "detail": t.detail, "reason": t.reason, "status": t.status} for t in tasks],
    }


def mark_task_done(task: AgentTask) -> AgentTask:
    if task.status != "done":
        task.status, task.done_at = "done", timezone.now()
        task.save(update_fields=["status", "done_at"])
        DecisionEvent.objects.create(assessment=task.assessment, event_type="agent_task_done", message=f"Done: {task.detail}")
    return task
