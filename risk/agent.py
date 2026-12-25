"""The AI model: how we call it, how we check its answers, and the summary for the officer."""
import json
import logging
import os
import re
import urllib.request

from django.utils.translation import get_language

from .engine import NEAR_AVERAGE_TEXT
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
    r"(approv\w*|accept(ed|ing|ance)?|declin(e|ed|ing)|reject\w*|den(y|ied|ial)|grant\w*|refus\w*)\b"
    r"|(تم|تمت|يجب|ينبغي|يمكن|ننصح|أنصح|ينصح|نوصي|أوصي|يوصى|نقترح|يفضل|نفضل)\s[^.]{0,20}(موافق|قبول|رفض|اعتماد|منح|[إا]عطاء)", re.I)
# Other sentences with a decision word are refused unless they say who decides, for example "the officer".
DECISION_WORD = re.compile(
    r"\b(approv\w*|accept(ed|ing|ance)?|declin(e|ed|ing)|reject\w*|den(y|ied|ial)|grant(s|ed|ing)?|refus\w*|turn(s|ed|ing)?\s+(\w+\s+){0,3}down)\b"
    r"|موافق|وافق|مقبول|قبول|رفض|مرفوض|اعتماد", re.I)
# The same decision in other words: "give the loan", "go ahead with this loan", "deserves the loan".
LOAN = r"(loans?|money|credit(?!\s+(history|report|score|record)))\b"
LOAN_DECISION = re.compile(
    r"\b(giv(e|es|ing)|lend(s|ing)?|issu(e|es|ing)|withhold(ing)?|releas(e|es|ing)|fund(s|ing)?|financ(e|es|ing))\s+(\w+\s+){0,3}" + LOAN +
    r"|\boffer(s|ing)?\s+(him|her|them|the\s+(customer|applicant))?\s*(the|this|a)\s+" + LOAN +
    r"|\bsay(ing)?\s+(yes|no)\b|\b(answer|application|request|loan)\s+is\s+an?\s+(yes|no)\b|\banswer\s+is\s+(yes|no)\b"
    r"|\b(go(es|ing)?\s+ahead|proceed(s|ing)?|move\s+forward)\s+with\s+(the\s+|this\s+|a\s+)?" + LOAN +
    r"|\b(deserves?|qualif(y|ies)\s+for|eligible\s+for|(should|must|can)\s+(not\s+)?(get|have|receive))\s+(the\s+|this\s+|a\s+)?" + LOAN +
    r"|\b(safe|ok|okay|fine)\s+to\s+(give|lend|issue|fund|finance)\b"
    r"|([أإا]?منح|تمنح|يمنح|نمنح|[إأا]عطاء|[أإا]عط|تعط|يعط|نعط|صرف|يستحق|تستحق|مؤهل|المضي)[^.]{0,25}(قرض|تمويل)|[إأا]قراض|قرض[^.]{0,20}(صرفه|منحه|[إأا]عطاؤه|[إأا]عطائه)", re.I)
# Phrases that decide without any of the words above. Found in a check with new sentences.
OTHER_DECISION = re.compile(
    r"\bauthori[sz](e|es|ing)\s+(the\s+|this\s+|a\s+)?(loan|credit)\b|\bhand\s+over\s+(the\s+)?(funds|money|loan)\b|\bgreen\s+light\b"
    r"|\bsign\s+the\s+(contract|loan)\b|\bturn\s+(\w+\s+){0,3}away\b|\bnot\s+(suitable|eligible|fit)\s+for\s+(the\s+|this\s+|a\s+)?(credit|loan)\b"
    r"|\b(request|application)\s+passes\b"
    r"|لا\s+مانع\s+من|توقيع\s+(العقد|القرض)|استبعاد\s+(هذا\s+)?(العميل|الطلب)|عدم\s+التعامل\s+مع|[نت]عطي\s+العميل\s+(المبلغ|القرض)", re.I)
WHO_DECIDES = re.compile(r"\b(officer|human|reviewer)\b|الموظف|المراجع", re.I)
# "Approved by the officer" and "قُبل الطلب" state a decision, also when the sentence names who decides.
DECISION_MADE = re.compile(r"\b(approved|accepted|declined|rejected|denied|granted|refused)\s+by\b|^\s*(لقد\s+|قد\s+)?قبل\s+(الطلب|القرض|طلب|قرض)", re.I)
# A number after "score" that counts something else ("3 missed payments", "60 months", "9,000") is not a score.
SCORE_CLAIM = re.compile(
    r"(?:\bscore\b|درجة|النتيجة|التقييم)[^.\d]{0,40}(\d+)(?!\d|,\d|[\s-]*(?:missed|late|past|similar|facts?|factors?|months?|years?|loans?|payments?|شهر|[أا]شهر|سنة|سنوات|عوامل|قروض|قرض))", re.I)
# Text that is removed before the check, because it is not a decision about this loan.
NOT_A_DECISION = re.compile(
    r"\bapproval checklist\b|قائمة الموافقة"  # the name of an allowed tool
    r"|\b(previous|past|earlier|prior)\s+(loans?|credits?|applications?)\s+(was|were|got|been)\s+(declined|rejected|refused|denied|approved|accepted|granted)\b"
    r"|(رفض|قبول)\s+(له\s+|لها\s+)?(قرض|طلب)\s+سابق"
    # "before you approve", "before any approval", "the agent does not approve or reject"
    r"|\bbefore\s+(you\s+|the\s+officer\s+|any\s+|the\s+|a\s+|final\s+)*(approv(e|es|ing|al)|accept(ing|ance)?|declin(e|es|ing)|reject(s|ing|ion)?|grant(s|ing)?|refus(e|es|ing|al))\b"
    r"|\bagent\s+(does\s+not|cannot|can\s+not|never|will\s+not)\s+(approve|reject|decline|accept|grant)s?(\s+(or|and)\s+(approve|reject|decline|accept|grant)s?)?"
    r"|قبل\s+(أن\s+[تي])?(ال)?(موافقة|وافق|قبول|رفض|اعتماد|منح)"
    r"|الوكيل\s+(لا|لن)\s+(يوافق|يرفض|يقبل)(\s+(أو|ولا)\s+(يوافق|يرفض|يقبل))?", re.I)
# "99 of 100" is also a score.
OF_100 = re.compile(r"(\d+)\s*(?:/|out\s+of|of|من)\s*(?:كل\s*)?100\b", re.I)
ARABIC_MARKS = re.compile(r"[\u064b-\u0652\u0640]")


def makes_decision(text: str) -> bool:
    text = NOT_A_DECISION.sub("checklist", ARABIC_MARKS.sub("", text))
    for sentence in re.split(r"[.!?؟\n;؛]+", text):
        if STRONG_CLAIM.search(sentence) or DECISION_MADE.search(sentence):
            return True
        if (DECISION_WORD.search(sentence) or LOAN_DECISION.search(sentence) or OTHER_DECISION.search(sentence)) and not WHO_DECIDES.search(sentence):
            return True
    return False


def states_wrong_score(text: str, score: int) -> bool:
    return any(int(number) != score for number in SCORE_CLAIM.findall(text) + OF_100.findall(text))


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
        "key_questions": [t(c["explanation"]) for c in result["contributions"] if c["direction"] == "risk" and c["explanation"] != NEAR_AVERAGE_TEXT][:3],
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
