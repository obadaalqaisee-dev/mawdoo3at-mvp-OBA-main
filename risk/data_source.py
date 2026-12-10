"""Data source for the agent: 1,000 past loans with their results (data/processed/past_loans.csv)."""
from __future__ import annotations

import csv
import math
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "processed" / "past_loans.csv"
CATEGORIES = ("checking_status", "credit_history", "savings", "housing", "purpose")
NUMBERS = ("duration_months", "employment_years", "installment_rate", "existing_credits")


class DataSourceError(Exception):
    """The past-loans file is missing or cannot be read."""


@lru_cache(maxsize=1)
def load_past_loans(path: str = str(DATA_FILE)) -> tuple[dict, ...]:
    try:
        with open(path, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
    except OSError as error:
        raise DataSourceError(f"past loans file not available ({error.__class__.__name__})") from error
    if not rows:
        raise DataSourceError("past loans file is empty")
    loans = []
    for row in rows:
        loan = {key: row[key] for key in CATEGORIES}
        for key in NUMBERS + ("credit_amount",):
            loan[key] = float(row[key])
        loan["repaid"] = row["repaid"] == "1"
        loans.append(loan)
    return tuple(loans)


def _distance(a: dict, b: dict) -> float:
    """Smaller is more similar. Age is not used."""
    d = sum(a[key] != b[key] for key in CATEGORIES)
    d += abs(a["duration_months"] - b["duration_months"]) / 24
    d += abs(math.log(max(a["credit_amount"], 1)) - math.log(max(b["credit_amount"], 1)))
    d += abs(a["employment_years"] - b["employment_years"]) / 4
    d += abs(a["installment_rate"] - b["installment_rate"]) / 2
    d += abs(a["existing_credits"] - b["existing_credits"]) / 3
    return d


def similar_loans(application: dict, k: int = 50, path: str = str(DATA_FILE)) -> dict:
    """Find the k most similar past loans and how many of them were not repaid."""
    loans = load_past_loans(path)
    nearest = sorted(loans, key=lambda loan: _distance(application, loan))[:k]
    not_repaid = sum(not loan["repaid"] for loan in nearest)
    return {
        "compared_with": len(nearest),
        "not_repaid": not_repaid,
        "not_repaid_rate": round(not_repaid / len(nearest), 3),
        "all_loans": len(loans),
        "all_not_repaid_rate": round(sum(not loan["repaid"] for loan in loans) / len(loans), 3),
    }
