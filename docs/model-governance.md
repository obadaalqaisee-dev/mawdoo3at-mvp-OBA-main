# Model governance and responsible-use note

## Status

`baseline-uci-german-credit-v0.1` is an educational and product-validation baseline. It is a transparent hand-authored scoring function that mirrors selected feature families from the public UCI Statlog German Credit Data. It has not been trained, calibrated, or validated on a lender’s current population.

## Data provenance

The data source is the UCI Machine Learning Repository record for Statlog (German Credit Data). UCI describes 1,000 instances, 20 features, categorical and integer inputs, no missing values, and a binary good/bad credit-risk target. UCI also publishes a cost matrix where treating a bad customer as good is more costly than treating a good customer as bad. The repository includes the source URL and a reproducible fetch script.

Source: https://archive.ics.uci.edu/dataset/144/statlog%2Bgerman%2Bcredit%2Bdata

## Controls already present in the MVP

- Input fields, choices and number ranges are validated in the Django API.
- The baseline excludes the `foreign worker` and personal-status attributes from the serving score.
- The output includes model version, probability, risk band, confidence, top contributions, and a limitation disclaimer.
- The AI Agent is instructed to explain the fixed output rather than replace it.
- Human review and approval events are recorded through the API (a decline event type is accepted; the page has no decline button yet).
- Assessment creation and decision events have separate database tables.

## Required controls before production

1. **Outcome definition:** define default, cure, observation window, materiality threshold, and treatment of restructures.
2. **Data quality:** establish schemas, missingness rules, leakage checks, lineage, retention, and access controls.
3. **Validation:** use temporal holdouts where relevant; report calibration, discrimination, confidence intervals, stability, and economic cost.
4. **Fairness:** test the legally relevant groups for disparate error rates, calibration, approval-rate differences, and proxy effects. Do not rely on a single fairness metric.
5. **Human oversight:** document who can override the model, what evidence is required, and how overrides are monitored.
6. **Security:** isolate tenants, encrypt sensitive data, minimize PII, redact logs, rotate credentials, and define deletion workflows.
7. **Operations:** add monitoring for drift, missing features, latency, LLM failures, and policy changes. Keep rollbackable model versions.
8. **Regulatory review:** assess local consumer-credit, data-protection, automated-decision, recordkeeping, and explainability requirements before launch.

NIST’s AI Risk Management Framework is a useful general reference for incorporating trustworthiness considerations into design, development, use, and evaluation. The European Banking Authority’s guidance on the definition of default is relevant to lenders that operate within its regulatory perimeter, but neither source replaces market-specific legal advice.

Sources:

- https://www.nist.gov/itl/ai-risk-management-framework
- https://www.eba.europa.eu/activities/single-rulebook/regulatory-activities/credit-risk/guidelines-application-definition-default
