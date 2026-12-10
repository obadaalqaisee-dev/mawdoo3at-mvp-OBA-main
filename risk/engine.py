from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

MODEL_VERSION = "baseline-uci-german-credit-v0.1"


@dataclass
class Contribution:
    key: str
    label: str
    value: int
    direction: str
    explanation: str


@dataclass
class AssessmentResult:
    risk_score: int
    probability_of_default: float
    risk_band: str
    decision: str
    confidence: int
    model_version: str
    contributions: list[dict[str, Any]]
    recommended_actions: list[str]
    disclaimer: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _clamp(value: float, low: float, high: float) -> float:
    return min(max(value, low), high)


def _add(items: list[Contribution], key: str, label: str, value: int, explanation: str) -> None:
    items.append(Contribution(key, label, value, "risk" if value >= 0 else "protective", explanation))


def score_application(data: dict[str, Any]) -> AssessmentResult:
    contributions: list[Contribution] = []
    checking = {"overdrawn": 14, "under_200": 8, "above_200": -7, "no_account": 11}[data["checking_status"]]
    _add(contributions, "checking_status", "Checking account position", checking, "Limited or negative liquidity increases repayment pressure." if checking > 0 else "A healthier checking position is a protective signal.")
    history = {"critical": 17, "delay": 10, "existing_paid": 2, "all_paid": -9, "none": 5}[data["credit_history"]]
    _add(contributions, "credit_history", "Credit repayment history", history, "Past payment stress is one of the strongest observed risk drivers." if history > 0 else "Consistent repayment history reduces observed default risk.")
    duration = 12 if data["duration_months"] > 48 else 7 if data["duration_months"] > 36 else -3 if data["duration_months"] < 18 else 2
    _add(contributions, "duration_months", "Loan duration", duration, "Longer exposure increases the time window for repayment stress." if duration > 0 else "A shorter term reduces exposure duration.")
    amount = 12 if data["credit_amount"] > 8000 else 6 if data["credit_amount"] > 5000 else -4 if data["credit_amount"] < 2000 else 2
    _add(contributions, "credit_amount", "Requested amount", amount, "The requested amount is high relative to the baseline training profile." if amount > 0 else "A smaller request lowers modeled exposure.")
    savings = {"under_100": 12, "unknown": 9, "100_500": 5, "500_1000": 0, "above_1000": -7}[data["savings"]]
    _add(contributions, "savings", "Savings buffer", savings, "A limited cash buffer may reduce resilience to income shocks." if savings > 0 else "A stronger savings buffer supports repayment resilience.")
    employment = 10 if data["employment_years"] < 1 else 5 if data["employment_years"] < 4 else -5 if data["employment_years"] >= 7 else 0
    _add(contributions, "employment_years", "Employment stability", employment, "Short employment tenure creates income-stability uncertainty." if employment > 0 else "Longer employment tenure is a protective stability signal.")
    installment = 10 if data["installment_rate"] >= 4 else 5 if data["installment_rate"] == 3 else -2
    _add(contributions, "installment_rate", "Installment burden", installment, "A higher installment share can leave less disposable income for shocks." if installment > 0 else "A lower installment share leaves more repayment headroom.")
    age = 6 if data["age_years"] < 25 else -3 if data["age_years"] > 50 else 0
    _add(contributions, "age_years", "Age profile", age, "The baseline has less historical support for this age band." if age > 0 else "The age band is closer to the baseline population profile.")
    credits = 7 if data["existing_credits"] > 3 else -3 if data["existing_credits"] == 0 else 0
    _add(contributions, "existing_credits", "Existing bank credits", credits, "Multiple active credits may indicate higher aggregate obligation." if credits > 0 else "Few existing credits reduce modeled obligation stacking.")
    housing = 4 if data["housing"] == "rent" else -4 if data["housing"] == "own" else 1
    _add(contributions, "housing", "Housing profile", housing, "The housing profile provides less stability signal in this baseline." if housing > 0 else "The housing profile is a modest protective signal in this baseline.")

    score = round(_clamp(28 + sum(item.value for item in contributions), 5, 95))
    probability = round(_clamp(0.04 + score * 0.0082, 0.04, 0.86), 3)
    band = "low" if score <= 32 else "medium" if score <= 58 else "high"
    decision = "approve" if band == "low" else "review" if band == "medium" else "decline"
    distance = min(abs(score - 32.5), abs(score - 58.5))  # distance from the low/medium and medium/high limits
    confidence = round(_clamp(58 + distance, 58, 88))
    actions = {
        "approve": ["Proceed with standard affordability checks.", "Record the final human decision and supporting evidence."],
        "review": ["Request income verification and current obligations.", "Consider a lower amount or shorter term before approval.", "Route to a senior reviewer for a documented decision."],
        "decline": ["Do not auto-approve this application.", "Offer a manual review path with additional evidence.", "Consider a lower exposure, guarantor, or secured structure if policy allows."],
    }[decision]
    ordered = sorted((asdict(item) for item in contributions), key=lambda item: abs(item["value"]), reverse=True)
    return AssessmentResult(score, probability, band, decision, confidence, MODEL_VERSION, ordered, actions, "Decision support only. This baseline is not a regulated credit decision and requires local validation, calibration, fairness testing, human oversight, and legal review before production use.")
