# Model and data notes

- **Model:** `scorecard-south-german-v1.0`, a logistic-regression scorecard with 6 facts. Code: `scripts/train_score.py`. Points and test results: `risk/weights.json`.
- **Data:** UCI "South German Credit (UPDATE)", id 573: 1,000 loans, 300 not repaid. It corrects wrong labels in the older Statlog file. See `data/README.md`.
- **Not used:** age, sex, family status and nationality.
- **Levels:** low is up to 20 of 100 not repaid, medium up to 45, high above 45.

## Controls in the app

- Every input is checked on the server.
- The agent can only use four tools, and none of them approves or rejects.
- AI text that makes a decision or states another score is replaced by the ready text.
- The final decision is saved once, with the username and the time.
- The model version and the full score output are saved with each assessment.

## Needed before real use

1. The lender's own data and a clear definition of "not repaid".
2. Tests over time, a fairness test for the groups the law protects, and monitoring for changes.
3. Privacy, security and legal review. See the [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework).
