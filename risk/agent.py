import json
import logging
import os
import re
import urllib.request

logger = logging.getLogger(__name__)

# Challenge 6: only these fields are sent to the AI (no name, reference or age).
AGENT_FIELDS = (
    "checking_status", "duration_months", "credit_history", "purpose", "credit_amount",
    "savings", "employment_years", "installment_rate", "existing_credits", "housing",
)
# Challenge 4: phrases that mean the AI made a lending decision.
DECISION_CLAIM = re.compile(
    r"\b(loan|application|applicant|credit)\s+(is|was|has been)\s+(approved|accepted|declined|rejected)\b"
    r"|\b(approve|accept|decline|reject)\s+(the|this)\s+(loan|application|applicant)\b", re.I)
SCORE_CLAIM = re.compile(r"\bscore\s*(?:is|of|:|=)?\s*(\d+)", re.I)


def parse_brief(content: str, result: dict) -> dict:
    """Read and check the AI reply. Raise ValueError so the ready summary is used instead."""
    # Challenge 3: find the JSON even if the AI wrote words or ``` marks around it.
    start, end = content.find("{"), content.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in reply")
    parsed = json.loads(content[start:end + 1])
    brief = {}
    for key in ("summary", "suggested_next_step", "governance_note"):
        if not isinstance(parsed.get(key), str) or not parsed[key].strip():
            raise ValueError(f"missing or invalid {key}")
        brief[key] = parsed[key].strip()
    questions = parsed.get("key_questions")
    if not isinstance(questions, list) or not questions or not all(isinstance(q, str) for q in questions):
        raise ValueError("key_questions must be a list of text")
    brief["key_questions"] = questions[:3]
    # Challenge 4: the AI must not decide, and must not state a different score.
    text = " ".join([brief["summary"], brief["suggested_next_step"], brief["governance_note"], *brief["key_questions"]])
    if DECISION_CLAIM.search(text):
        raise ValueError("reply makes a lending decision")
    if any(int(number) != result["risk_score"] for number in SCORE_CLAIM.findall(text)):
        raise ValueError("reply states a different score")
    return brief


class LLMUnavailable(Exception):
    """No key, or the AI service could not be reached."""


def call_llm(messages: list, max_tokens: int = 650) -> str:
    """Send messages to the AI model and return its text. Raises LLMUnavailable if it cannot be reached."""
    api_url = os.getenv("LLM_API_URL") or os.getenv("BUILT_IN_FORGE_API_URL")
    api_key = os.getenv("LLM_API_KEY") or os.getenv("BUILT_IN_FORGE_API_KEY")
    model = os.getenv("LLM_MODEL") or "llama-3.3-70b-versatile"
    if not api_url or not api_key:
        raise LLMUnavailable("no AI key")
    base_url = api_url.rstrip("/")
    if base_url.endswith("/chat/completions"):
        endpoint = base_url
    elif base_url.endswith("/v1"):
        endpoint = f"{base_url}/chat/completions"
    else:
        endpoint = f"{base_url}/v1/chat/completions"
    payload = json.dumps({"model": model, "max_completion_tokens": max_tokens, "messages": messages}).encode()
    request = urllib.request.Request(endpoint, data=payload,
                                     headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
                                              "User-Agent": "mawdoo3at-mvp/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            body = json.loads(response.read())
    except (OSError, ValueError) as error:  # network, timeout, HTTP error or a reply that is not JSON
        raise LLMUnavailable(f"{type(error).__name__}: {error}") from error
    return body.get("choices", [{}])[0].get("message", {}).get("content", "") or ""


def fallback_brief(result: dict) -> dict:
    risk_items = [item["explanation"] for item in result["contributions"] if item["direction"] == "risk"][:3]
    return {
        "summary": f"The application is classified as {result['risk_band']} risk with a modeled probability of default of {result['probability_of_default'] * 100:.1f}%. The recommended workflow is {result['decision']}.",
        "key_questions": risk_items,
        "suggested_next_step": result["recommended_actions"][0],
        "governance_note": "The agent explains model signals and does not replace a qualified human credit decision-maker.",
        "generated_by": "rules",
    }


def create_brief(application: dict, result: dict, use_llm: bool = True) -> dict:
    base = fallback_brief(result)
    if not use_llm:  # the AI was already unreachable in this run: do not wait for it again
        return base
    # Challenge 6: the age part of the score is not sent either.
    shared_result = {**result, "contributions": [c for c in result["contributions"] if c["key"] != "age_years"]}
    messages = [
        {"role": "system", "content": "You are a careful credit analyst copilot. Explain the fixed model output. Never invent facts, use protected attributes, make a final lending decision, or override the score. Return JSON with summary, key_questions, suggested_next_step, governance_note."},
        {"role": "user", "content": json.dumps({"application": {key: application[key] for key in AGENT_FIELDS}, "model_output": shared_result})},
    ]
    try:
        content = call_llm(messages)
        return {**parse_brief(content, result), "generated_by": "llm"}
    except Exception as error:
        # Challenge 5: any failure gives the ready summary, and the reason is written to the log.
        logger.warning("Agent brief fell back to rules: %s: %s", type(error).__name__, error)
        return base
