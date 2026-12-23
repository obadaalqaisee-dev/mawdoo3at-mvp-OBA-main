# Data

`processed/past_loans.csv` holds 1,000 past loans with their results. The agent uses it to find similar cases, and `scripts/train_score.py` uses it to learn the score points.

- **Source:** UCI Machine Learning Repository, [South German Credit (UPDATE), id 573](https://archive.ics.uci.edu/dataset/573/south+german+credit+update). It corrects wrong labels in the older Statlog file.
- **Build it again:** `python scripts/prepare_loans_data.py`
- **Left out on purpose:** age, sex, family status and foreign-worker fields.
- **Licence:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as stated on the UCI page. Name the source when you share the file (DOI [10.24432/C5QG88](https://doi.org/10.24432/C5QG88)). We changed the codes into words and left out some fields.
- The loans are from Germany, 1973–1975. They do not describe today's customers.
