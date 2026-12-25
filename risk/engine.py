"""The risk score. The points are learned from past loans by scripts/train_score.py (risk/weights.json)."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

MODEL_VERSION = "scorecard-south-german-v1.0"

# The 6 facts used by the score and their groups. Age is never used.
FEATURES = {
    "checking_status": ["overdrawn", "under_200", "above_200", "no_account"],
    "credit_history": ["critical", "delay", "none", "existing_paid", "all_paid"],
    "savings": ["under_100", "100_500", "500_1000", "above_1000", "unknown"],
    "duration_months": ["short", "medium", "long"],
    "credit_amount": ["normal", "large"],
    "employment_years": ["under_1", "1_to_4", "over_4"],
}
# label, text when the points raise the risk, text when they lower it
EXPLAIN = {
    "checking_status": ("Checking account", "Customers with this account status missed payments more often.", "Customers with this account status repaid more often."),
    "credit_history": ("Credit history", "This repayment history is linked to more missed payments.", "This repayment history is linked to fewer missed payments."),
    "savings": ("Savings", "Savings are low or unknown.", "Savings can cover a difficult period."),
    "duration_months": ("Loan duration", "A longer loan has more time for problems.", "A short loan has less time for problems."),
    "credit_amount": ("Requested amount", "The amount is large.", "The amount is not large."),
    "employment_years": ("Employment", "The customer started this job a short time ago.", "The customer has a stable job."),
}
# These groups are close to the average customer, so the texts above would say too much.
NEAR_AVERAGE = {("checking_status", "under_200"), ("credit_history", "existing_paid"), ("credit_history", "none"), ("employment_years", "1_to_4")}
NEAR_AVERAGE_TEXT = "Close to the average customer: only a small effect."
ACTIONS = {
    "approve": "Do the standard checks, then record your decision.",
    "review": "Check the income and the current loans before you decide.",
    "decline": "Ask a senior reviewer to check this case before you decide.",
}


def group_of(feature: str, value: Any) -> str:
    """Put a value in its group, for example 24 months -> medium."""
    if feature == "duration_months":
        return "short" if value < 18 else "medium" if value <= 36 else "long"
    if feature == "credit_amount":
        return "normal" if value <= 8000 else "large"
    if feature == "employment_years":
        return "under_1" if value < 1 else "1_to_4" if value < 4 else "over_4"
    return value


def band_for(probability: float) -> str:
    return "low" if probability <= 0.20 else "medium" if probability <= 0.45 else "high"


def load_weights() -> dict:
    return json.loads(Path(__file__).with_name("weights.json").read_text(encoding="utf-8"))


def score_application(data: dict[str, Any]) -> dict[str, Any]:
    """Score from 5 to 95: the estimated number of customers out of 100 who do not repay."""
    weights = load_weights()
    contributions = []
    for feature in FEATURES:
        group = group_of(feature, data[feature])
        points = weights["points"][feature][group]
        label, risk_text, safe_text = EXPLAIN[feature]
        direction = "risk" if points > 0 else "protective" if points < 0 else "neutral"
        text = risk_text if points > 0 else safe_text if points < 0 else "No clear effect."
        if (feature, group) in NEAR_AVERAGE:
            text = NEAR_AVERAGE_TEXT
        contributions.append({"key": feature, "label": label, "value": points, "direction": direction, "explanation": text})
    total = weights["base"] + sum(item["value"] for item in contributions)
    probability = min(max(1 / (1 + math.exp(-total / 10)), 0.05), 0.95)
    score = round(probability * 100)
    band = band_for(probability)  # the same rule as in scripts/train_score.py
    if band != band_for(score / 100):
        score += 1  # 20.3 is above the limit of 20, so show 21: the number and the level always agree
    decision = {"low": "approve", "medium": "review", "high": "decline"}[band]
    return {
        "risk_score": score,
        "probability_of_default": round(probability, 3),
        "risk_band": band,
        "decision": decision,  # a recommendation only; the officer decides
        "model_version": MODEL_VERSION,
        "contributions": sorted(contributions, key=lambda item: abs(item["value"]), reverse=True),
        "recommended_action": ACTIONS[decision],
    }
