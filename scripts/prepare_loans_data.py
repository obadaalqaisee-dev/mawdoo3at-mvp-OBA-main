"""Build data/processed/past_loans.csv, the data source the AI agent uses to find similar past loans.

Source: UCI Machine Learning Repository, "South German Credit (UPDATE)" (id 573).
License: check the UCI page before sharing the data. The same data listed under id 522 is CC BY 4.0.
This is the corrected version of the Statlog German Credit data: the old version has wrong code labels.

Usage:
    python scripts/prepare_loans_data.py              # downloads the source file
    python scripts/prepare_loans_data.py FILE.asc     # uses a file you already downloaded
"""
from __future__ import annotations

import csv
import io
import json
import pathlib
import sys
import urllib.request
import zipfile

URL = "https://archive.ics.uci.edu/static/public/573/south+german+credit+update.zip"
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "past_loans.csv"

# Codes of the corrected data, changed into the same words our form uses.
CHECKING = {1: "no_account", 2: "overdrawn", 3: "under_200", 4: "above_200"}
HISTORY = {0: "delay", 1: "critical", 2: "none", 3: "existing_paid", 4: "all_paid"}
PURPOSE = {0: "other", 1: "car", 2: "car", 3: "household", 4: "household", 5: "household",
           6: "home", 7: "education", 8: "other", 9: "education", 10: "business"}
SAVINGS = {1: "unknown", 2: "under_100", 3: "100_500", 4: "500_1000", 5: "above_1000"}
EMPLOYMENT_YEARS = {1: 0, 2: 0.5, 3: 2, 4: 5, 5: 8}  # middle of each group
HOUSING = {1: "free", 2: "rent", 3: "own"}
EXISTING_CREDITS = {1: 1, 2: 2, 3: 4, 4: 6}         # middle of each group
# Age, sex, family status and foreign-worker fields are left out on purpose.
FIELDS = ["checking_status", "duration_months", "credit_history", "purpose", "credit_amount", "savings",
          "employment_years", "installment_rate", "existing_credits", "housing", "repaid"]


def read_source(path: str | None) -> str:
    if path:
        return pathlib.Path(path).read_text(encoding="utf-8")
    with urllib.request.urlopen(URL, timeout=60) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))
    return archive.read("SouthGermanCredit.asc").decode("utf-8")


def main() -> None:
    lines = read_source(sys.argv[1] if len(sys.argv) > 1 else None).split()
    header_size = 21
    header, values = lines[:header_size], lines[header_size:]
    rows = [dict(zip(header, map(int, values[i:i + header_size]))) for i in range(0, len(values), header_size)]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for r in rows:
            writer.writerow({
                "checking_status": CHECKING[r["laufkont"]],
                "duration_months": r["laufzeit"],
                "credit_history": HISTORY[r["moral"]],
                "purpose": PURPOSE[r["verw"]],
                "credit_amount": r["hoehe"],
                "savings": SAVINGS[r["sparkont"]],
                "employment_years": EMPLOYMENT_YEARS[r["beszeit"]],
                # in the source 1 means the highest burden (>= 35% of income); our form uses 4 for that
                "installment_rate": 5 - r["rate"],
                "existing_credits": EXISTING_CREDITS[r["bishkred"]],
                "housing": HOUSING[r["wohn"]],
                "repaid": r["kredit"],
            })
    (OUT.parent / "past_loans.provenance.json").write_text(json.dumps({
        "source": URL, "dataset": "South German Credit (UPDATE), UCI id 573", "license": "Check the UCI page (the same data under UCI id 522 is listed as CC BY 4.0)",
        "rows": len(rows), "repaid": sum(r["kredit"] for r in rows), "fields": FIELDS,
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(rows)} past loans to {OUT}")


if __name__ == "__main__":
    main()
