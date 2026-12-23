# Data

`processed/past_loans.csv` holds 1,000 past loans with their results. The agent uses it to find similar cases, and `scripts/train_score.py` uses it to learn the score points.

- **Source:** UCI Machine Learning Repository, [South German Credit (UPDATE), id 573](https://archive.ics.uci.edu/dataset/573/south+german+credit+update). It corrects wrong labels in the older Statlog file.
- **Build it again:** `python scripts/prepare_loans_data.py`
- **Left out on purpose:** age, sex, family status and foreign-worker fields.
- **Licence:** check the UCI page before you share the file.
- The loans are from Germany, 1973–1975. They do not describe today's customers.
