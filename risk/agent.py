"""The AI model: how we call it, how we check its answers, and the summary for the officer."""
import json
import logging
import os
import re
import urllib.request

from django.utils.translation import get_language

from .texts import t

logger = logging.getLogger(__name__)

# Only these fields are sent to the AI (no name and no reference).
AGENT_FIELDS = (
    "checking_status", "duration_months", "credit_history", "purpose", "credit_amount",
    "savings", "employment_years", "installment_rate", "existing_credits", "housing",
)

# ---- Checks on AI text. A wrong refusal is safe: the ready text is used instead.
# A sentence that recommends or states a decision is always refused.
STRONG_CLAIM = re.compile(
    r"\b(should|must|can|could|is|was|been|be|get|recommend\w*|suggest\w*|advise\w*)\s+(?:(?:to|be|that|we|you|not|an?|the)\s+)*"
    r"(approv\w*|accept(ed|ing|ance)?|declin(e|ed|ing)|reject\w*|den(y|ied|ial))\b"
    r"|(تم|تمت|يجب|ينبغي|يمكن|ننصح|أنصح|ينصح|نوصي|أوصي|يوصى|نقترح)\s[^.]{0,20}(موافق|قبول|رفض|اعتماد)", re.I)
# Other sentences with a decision word are refused unless they say who decides, for example "the officer".
DECISION_WORD = re.compile(
    r"\b(approv\w*|accept(ed|ing|ance)?|declin(e|ed|ing)|reject\w*|den(y|ied|ial))\b|موافق|مقبول|قبول|رفض|مرفوض|اعتماد", re.I)
WHO_DECIDES = re.compile(r"\b(officer|human|reviewer|agent|before)\b|الموظف|المراجع|الوكيل|قبل ", re.I)
SCORE_CLAIM = re.compile(r"(?:\bscore\b|درجة|النتيجة|التقييم)[^.\d]{0,40}(\d+)", re.I)
TOOL_NAME = re.compile(r"\bapproval checklist\b|قائمة الموافقة", re.I)  # the name of an allowed tool, not a decision
ARABIC_MARKS = re.compile(r"[\u064b-\u0652\u0640]")


def makes_decision(text: str) -> bool:
    text = TOOL_NAME.sub("checklist", ARABIC_MARKS.sub("", text))
    for sentence in re.split(r"[.!?؟\n;؛]+", text):
        if STRONG_CLAIM.search(sentence):
            return True
        if DECISION_WORD.search(sentence) and not WHO_DECIDES.search(sentence):
            return True
    return False


def states_wrong_score(text: str, score: int) -> bool:
    return any(int(number) != score for number in SCORE_CLAIM.findall(text))


def parse_brief(content: str, result: dict) -> dict:
    """Read and check the AI reply. Raise ValueError so the ready summary is used instead."""
    parsed = read_json(content)
    brief = {}
    for key in ("summary", "suggested_next_step"):
        if not isinstance(parsed.get(key), str) or not parsed[key].strip():
            raise ValueError(f"missing or invalid {key}")
        brief[key] = parsed[key].strip()[:1000]
    questions = parsed.get("key_questions")
    if not isinstance(questions, list) or not questions or not all(isinstance(q, str) for q in questions):
        raise ValueError("key_questions must be a list of text")
    brief["key_questions"] = [q.strip()[:300] for q in questions[:3]]
    for text in (brief["summary"], brief["suggested_next_step"], *brief["key_questions"]):
        if makes_decision(text):
            raise ValueError("reply makes a lending decision")
        if states_wrong_score(text, result["risk_score"]):
            raise ValueError("reply states a different score")
    return brief


def read_json(content: str) -> dict:
    """Find the JSON object even if the AI wrote words or ``` marks around it."""
    start, end = content.find("{"), content.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in reply")
    return json.loads(content[start:end + 1])


class LLMUnavailable(Exception):
    """No key, or the AI service could not be reached."""


def call_llm(messages: list) -> str:
    """Send messages to the AI model and return its text. Raises LLMUnavailable if it cannot be reached."""
    api_url, api_key = os.getenv("LLM_API_URL"), os.getenv("LLM_API_KEY")
    model = os.getenv("LLM_MODEL") or "openai/gpt-oss-120b"
    if not api_url or not api_key:
        raise LLMUnavailable("no AI key")
    payload = {"model": model, "messages": messages, "max_completion_tokens": 1000,
               "response_format": {"type": "json_object"}}
    if "gpt-oss" in model:  # this model thinks before it answers; keep the thinking short
        payload["reasoning_effort"] = "low"
    request = urllib.request.Request(
        api_url.rstrip("/") + "/chat/completions", data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "User-Agent": "mawdoo3at/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            body = json.loads(response.read())
    except (OSError, ValueError) as error:  # network, timeout, HTTP error or a reply that is not JSON
        raise LLMUnavailable(f"{type(error).__name__}: {error}") from error
    return body["choices"][0]["message"]["content"] or ""


def answer_language() -> str:
    return "Arabic" if (get_language() or "").startswith("ar") else "English"


def ready_brief(result: dict) -> dict:
    """The summary written by rules, in the current language."""
    band = t({"low": "low risk", "medium": "medium risk", "high": "high risk"}[result["risk_band"]])
    return {
        "summary": t("This application is {band}: about {score} of 100 similar customers do not repay.").format(band=band, score=result["risk_score"]),
        "key_questions": [t(c["explanation"]) for c in result["contributions"] if c["direction"] == "risk"][:3],
        "suggested_next_step": t(result.get("recommended_action", "Check the income and the current loans before you decide.")),
        "generated_by": "rules",
    }


def create_brief(application: dict, result: dict, use_llm: bool = True) -> dict:
    if not use_llm:  # the AI was already unreachable in this run: do not wait for it again
        return ready_brief(result)
    messages = [
        {"role": "system", "content": "You help a bank officer understand a fixed risk score. Explain the score and its drivers in simple words. "
                                      "Never invent facts, never recommend approving or rejecting, and never change the score. "
                                      'Return JSON: {"summary": "2 short sentences", "key_questions": ["up to 3 questions for the customer"], '
                                      '"suggested_next_step": "one check to do"}. ' f"Write the values in {answer_language()}."},
        {"role": "user", "content": json.dumps({
            "application": {key: application[key] for key in AGENT_FIELDS},
            "score": {key: result[key] for key in ("risk_score", "risk_band", "contributions")}})},
    ]
    try:
        return {**parse_brief(call_llm(messages), result), "generated_by": "llm"}
    except Exception as error:  # any failure gives the ready summary, and the reason is written to the log
        logger.warning("Agent brief fell back to rules: %s: %s", type(error).__name__, error)
        return ready_brief(result)
