"""Learn the score points from the 1,000 past loans and write risk/weights.json.

Method: logistic regression (plain Python, no extra packages). Every answer in the form gets points;
points above 0 raise the risk, points below 0 lower it. Age, sex and nationality are never used.
The quality numbers come from 5-fold cross-validation: each loan is judged by a model that did not see it.

Usage: python scripts/train_score.py
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from risk.data_source import load_past_loans  # noqa: E402
from risk.engine import FEATURES, band_for, group_of  # noqa: E402

SCALE = 10      # 10 points = 1 step of log-odds
RIDGE = 4.0     # keeps the points of rare answers small
OUT = ROOT / "risk" / "weights.json"


def sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def train(loans: list[dict]) -> dict:
    """Return {"base": points, "points": {feature: {group: points}}}. 0 points = the average customer."""
    rows = [[(f, group_of(f, loan[f])) for f in FEATURES] for loan in loans]
    target = [0 if loan["repaid"] else 1 for loan in loans]
    weights = {(f, g): 0.0 for f, groups in FEATURES.items() for g in groups}
    base, rate = 0.0, 1.5
    for _ in range(1500):
        grad, grad_base = {key: RIDGE * w for key, w in weights.items()}, 0.0
        for row, y in zip(rows, target):
            error = sigmoid(base + sum(weights[key] for key in row)) - y
            grad_base += error
            for key in row:
                grad[key] += error
        base -= rate * grad_base / len(rows)
        for key in weights:
            weights[key] -= rate * grad[key] / len(rows)
    points: dict = {}
    for f, groups in FEATURES.items():
        average = sum(weights[(f, group_of(f, loan[f]))] for loan in loans) / len(loans)
        base += average
        points[f] = {g: round((weights[(f, g)] - average) * SCALE) for g in groups}
    return {"base": round(base * SCALE, 1), "points": points}


def predict(model: dict, loan: dict) -> float:
    return sigmoid((model["base"] + sum(model["points"][f][group_of(f, loan[f])] for f in FEATURES)) / SCALE)


def cross_validate(loans: list[dict], folds: int = 5) -> dict:
    loans = loans[:]
    random.Random(42).shuffle(loans)
    results = []
    for k in range(folds):
        model = train([loan for i, loan in enumerate(loans) if i % folds != k])
        results += [(predict(model, loan), not loan["repaid"]) for loan in loans[k::folds]]
    bad, good = [p for p, y in results if y], [p for p, y in results if not y]
    auc = sum((b > g) + 0.5 * (b == g) for b in bad for g in good) / (len(bad) * len(good))
    bands = {}
    for band in ("low", "medium", "high"):
        group = [(p, y) for p, y in results if band_for(p) == band]
        bands[band] = {"loans": len(group), "expected": round(sum(p for p, _ in group) / len(group), 3),
                       "actual": round(sum(y for _, y in group) / len(group), 3)}
    return {"auc": round(auc, 3), "bands": bands}


if __name__ == "__main__":
    data = list(load_past_loans())
    model = {**train(data), "validation": cross_validate(data)}
    OUT.write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(model, indent=2))
