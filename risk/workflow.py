"""The AI agent workflow: read -> compare -> check -> plan -> act -> report.

The agent can only use the tools in TOOLS. None of them approves or rejects a loan:
the final decision always stays with the loan officer.
"""
from __future__ import annotations

import json
import logging

from django.db import transaction
from django.utils import timezone

from .agent import AGENT_FIELDS, LLMUnavailable, answer_language, call_llm, create_brief, makes_decision, read_json, ready_brief
from .data_source import DataSourceError, similar_loans
from .engine import score_application
from .models import AgentRun, AgentTask, Assessment, DecisionEvent
from .texts import english, say, show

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
    "prepare_approval_checklist": "Prepare the standard checks. Only for low risk cases without problems. Needs 'reason'.",
}


# ---------------------------------------------------------------- step 3: check the application
def check_application(application: dict, result: dict, similar: dict | None) -> list[dict]:
    """Rules that find what needs attention. Each finding may lead to an action."""
    findings = []

    def add(text, tool, *documents):
        findings.append({"text": text, "tool": tool, "documents": list(documents)})

    band = result["risk_band"]
    if application["employment_years"] < 1:
        add(say("The customer has worked less than one year."), "request_documents", "employment letter")
    if application["installment_rate"] >= 4:
        add(say("The monthly payment is a large part of the income."), "request_documents", "income proof")
    if application["savings"] in ("under_100", "unknown") and application["credit_amount"] > 5000:
        add(say("Savings are low or unknown for a large loan."), "request_documents", "bank statements for the last 3 months")
    if application["credit_history"] in ("critical", "delay"):
        add(say("The customer had payment problems before."), "request_documents", "explanation of past payment problems")
    if application["existing_credits"] >= 3:
        add(say("The customer already has three or more loans."), "request_documents", "list of current loans")
    if band != "low":
        add(say("The risk level is high.") if band == "high" else say("The risk level is medium."), "route_to_senior_review")
        add(say("A smaller loan or a shorter duration may lower the risk."), "suggest_safer_terms")
    if similar and similar["not_repaid_rate"] >= 0.40:
        add(say("{bad} of {all} similar past loans were not repaid.", bad=similar["not_repaid"], all=similar["compared_with"]), "route_to_senior_review")
    if similar and similar["not_repaid_rate"] - result["probability_of_default"] >= 0.20:
        add(say("Similar past loans failed more often than the score expects."), "route_to_senior_review")
    if not findings:
        add(say("No problems were found."), "prepare_approval_checklist")
    return findings


# ---------------------------------------------------------------- step 4: plan
def _merge(actions: list[dict]) -> list[dict]:
    """One action per tool. Documents and reasons are combined."""
    merged: dict[str, dict] = {}
    for a in actions:
        m = merged.setdefault(a["tool"], {"tool": a["tool"], "documents": [], "reasons": []})
        m["documents"] += [d for d in a["documents"] if d not in m["documents"]]
        m["reasons"] += [r for r in a["reasons"] if r not in m["reasons"]]
    return list(merged.values())


def plan_with_rules(findings: list[dict]) -> list[dict]:
    return _merge([{"tool": f["tool"], "documents": f["documents"], "reasons": [f["text"]]} for f in findings])


def plan_with_llm(application: dict, result: dict, similar: dict | None, findings: list[dict]) -> list[dict]:
    """Ask the AI model to choose tools. Its answer is checked; anything not allowed is dropped."""
    prompt = {
        "application": {key: application[key] for key in AGENT_FIELDS},
        "score": {key: result[key] for key in ("risk_score", "risk_band")},
        "similar_past_loans": similar,
        "findings": [english(f["text"]) for f in findings],
        "tools": TOOLS,
        "allowed_documents": DOCUMENTS,
    }
    actions = read_json(call_llm([
        {"role": "system", "content": "You are a loan-processing agent. Choose the next steps by using only the given tools. "
                                      "You must never approve or reject a loan, and never use these words in a reason. Return JSON: "
                                      '{"actions": [{"tool": "...", "documents": ["..."], "reason": "one short sentence"}]}. '
                                      f"Write each reason in {answer_language()}. Keep tool and document names exactly as given."},
        {"role": "user", "content": json.dumps(prompt)},
    ])).get("actions")
    if not isinstance(actions, list):
        raise ValueError("plan has no list of actions")
    clear_case = any(f["tool"] == "prepare_approval_checklist" for f in findings)
    valid = []
    for a in actions[:6]:
        if not isinstance(a, dict) or not isinstance(a.get("tool"), str) or a["tool"] not in TOOLS:
            continue
        if a["tool"] == "prepare_approval_checklist" and not clear_case:
            continue  # the rules found a problem, so the checklist would send the wrong message
        reason = a.get("reason")
        if not isinstance(reason, str) or not reason.strip() or makes_decision(reason):
            continue
        documents = a.get("documents") if isinstance(a.get("documents"), list) else []
        documents = [d for d in documents if d in DOCUMENTS] if a["tool"] == "request_documents" else []
        if a["tool"] == "request_documents" and not documents:
            continue
        valid.append({"tool": a["tool"], "documents": documents, "reasons": [say(reason.strip()[:300])]})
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


# ---------------------------------------------------------------- step 5: act (the tools)
def suggest_safer_terms(application: dict) -> dict | None:
    """Try smaller amounts and shorter durations; return the smallest change with the lowest score."""
    amount, duration = application["credit_amount"], application["duration_months"]
    old_score = score_application(application)["risk_score"]
    best = None
    for months in (0, 12, 24):
        for share in (1, 0.8, 0.6):
            new_amount = amount if share == 1 else round(amount * share / 100) * 100
            new_duration = duration - months
            if new_amount < 100 or new_duration < 6:
                continue
            new = score_application({**application, "credit_amount": new_amount, "duration_months": new_duration})
            if new["risk_score"] < (best["score"] if best else old_score):
                best = {"score": new["risk_score"], "amount": new_amount, "duration": new_duration, "band": new["risk_band"]}
    if best is None:
        return None  # nothing useful to suggest
    return say("With an amount of {amount} for {duration} months, the score goes from {old} to {new} ({band}).",
               amount=f"{best['amount']:,}", duration=best["duration"], old=old_score, new=best["score"], band=f"{best['band']} risk")


def run_tool(action: dict, application: dict) -> dict | None:
    """Returns the task text for the officer, or None when the tool has nothing useful to add."""
    tool = action["tool"]
    if tool == "request_documents":
        return say("Ask the customer for: {documents}.", documents=action["documents"])
    if tool == "route_to_senior_review":
        return say("Send this case to a senior reviewer before any decision.")
    if tool == "suggest_safer_terms":
        return suggest_safer_terms(application)
    if tool == "prepare_approval_checklist":
        return say("Before you decide: check the ID, confirm the income, and confirm the bank account.")
    raise ValueError(f"unknown tool {tool}")


# ---------------------------------------------------------------- the whole run
def run_agent(assessment: Assessment) -> AgentRun:
    application = assessment.application
    result = assessment.result or score_application(application)
    steps = []

    def step(title, detail, problem=False):
        steps.append({"title": title, "detail": detail, "problem": problem})

    step("Read the application", say("The score is {score} of 100 ({band}).", score=result["risk_score"], band=f"{result['risk_band']} risk"))

    try:
        similar = similar_loans(application)
        step("Compared with past loans", say("{bad} of {all} similar past loans were not repaid.", bad=similar["not_repaid"], all=similar["compared_with"]))
    except DataSourceError as error:
        similar = None
        step("Compared with past loans", say("Skipped: {why}", why=str(error)), problem=True)

    findings = check_application(application, result, similar)
    step("Checked the application", say("Points that need attention: {count}.", count=sum(f["tool"] != "prepare_approval_checklist" for f in findings)))

    actions, planner, llm_reachable = make_plan(application, result, similar, findings)
    step("Planned the next steps", say("Planned by the AI model and checked by rules.") if planner != "rules" else say("Planned by rules."))

    tasks = []
    for action in actions:
        try:
            detail = run_tool(action, application)
        except Exception as error:  # one failed tool must not stop the others
            logger.warning("Agent tool %s failed: %s", action["tool"], error)
            step("A tool failed", say("The other steps continued."), problem=True)
            continue
        if detail is None:
            step("Tried safer terms", say("The score did not go down, so there is no suggestion."))
        else:
            tasks.append((action, detail))

    brief = create_brief(application, result, use_llm=llm_reachable)

    with transaction.atomic():
        run = AgentRun.objects.create(assessment=assessment, planner=planner, similar=similar or {}, brief=brief)
        created = 0
        for action, detail in tasks:
            if AgentTask.objects.filter(assessment=assessment, tool=action["tool"]).exists():
                continue  # this case already has the task, open or done
            AgentTask.objects.create(assessment=assessment, run=run, tool=action["tool"], detail=english(detail),
                                     reason=" ".join(english(r) for r in action["reasons"]),
                                     message={"detail": detail, "reasons": action["reasons"]})
            DecisionEvent.objects.create(assessment=assessment, event_type="agent_task_created", actor="ai-agent",
                                         message=f"{action['tool']}: {english(detail)}")
            created += 1
        step("Created the tasks", say("New tasks for the officer: {count}.", count=created))
        step("Wrote the summary", say("Written by the AI model.") if brief["generated_by"] == "llm" else say("Written by rules."))
        run.steps = steps
        run.save(update_fields=["steps"])
    return run


def run_to_dict(run: AgentRun) -> dict:
    """The run in the current language. Text written by the AI model stays in the language it was written in."""
    tasks = AgentTask.objects.filter(assessment=run.assessment).order_by("created_at", "id")
    brief = run.brief
    if brief.get("generated_by") == "rules" and run.assessment.result:
        brief = ready_brief(run.assessment.result)
    return {
        "run_id": run.id,
        "planner": run.planner,
        "steps": [{"title": show(s["title"]), "detail": show(s["detail"]), "problem": s.get("problem", False)} for s in run.steps],
        "brief": brief,
        "tasks": [{"id": task.id, "tool": task.tool, "status": task.status,
                   "detail": show(task.message.get("detail", task.detail)),
                   "reason": " ".join(show(r) for r in task.message.get("reasons", [task.reason]))} for task in tasks],
    }


def mark_task_done(task: AgentTask, actor: str) -> AgentTask:
    if task.status != "done":
        task.status, task.done_at = "done", timezone.now()
        task.save(update_fields=["status", "done_at"])
        DecisionEvent.objects.create(assessment=task.assessment, event_type="agent_task_done", actor=actor, message=f"Done: {task.detail}")
    return task
