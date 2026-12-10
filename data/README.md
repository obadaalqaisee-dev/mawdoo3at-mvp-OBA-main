# Credit risk data

The MVP is grounded in the public **Statlog (German Credit Data)** dataset from the UCI Machine Learning Repository. UCI describes 1,000 instances, 20 features, no missing values, and a binary good/bad credit-risk target. The source also publishes a cost matrix in which classifying a bad customer as good is more costly than the reverse.

Source: https://archive.ics.uci.edu/dataset/144/statlog+german+credit+data

The production product must not silently treat this historical dataset as a representative training population. Before real deployment, the lender must bring its own consented, legally usable, de-identified historical outcomes; define the default label and observation window; validate calibration; test subgroup performance and stability; and document model governance.

## Reproducible fetch

```bash
python3 scripts/fetch_uci_credit.py
```

The script downloads the UCI archive into `data/raw/` and writes a provenance file. It is intentionally separate from the serving path so a production environment never fetches unreviewed training data at request time.

## Agent data source

`processed/past_loans.csv` holds the 1,000 past loans that the AI agent uses to find similar cases. It is built by `scripts/prepare_loans_data.py` from the corrected version of the same German data (UCI "South German Credit (UPDATE)", id 573), because the code labels of the old Statlog file are wrong. Age, sex, family status and foreign-worker fields are left out. Check the licence on the UCI page before sharing the file.
