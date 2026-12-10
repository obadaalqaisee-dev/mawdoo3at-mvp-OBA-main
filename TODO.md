# Mawdoo3at delivery outcomes

## Working credit-officer demo

- [x] The application serves an English-only Django dashboard with overview, new assessment, portfolio, and model-governance views.
- [x] A credit officer can enter an applicant profile and receive an immediate risk score, probability-of-default estimate, risk band, confidence signal, model version, directional drivers, and recommended actions.
- [x] The interface is responsive at desktop and mobile widths and keeps the decision-support disclaimer visible in the workflow.

## Explainable risk and AI analyst brief

- [x] The baseline scorer is deterministic Python code with explicit input validation and human-readable contribution explanations.
- [x] The analyst brief is grounded in the fixed model output, asks review questions, suggests a next step, and states that the agent does not replace the human decision-maker.
- [x] The LLM path uses the server-side platform endpoint when configured and a deterministic rules fallback when it is unavailable.

## Persistence and auditability

- [x] Django models persist assessments and decision events through SQLite locally and MySQL through `DATABASE_URL`.
- [x] JSON endpoints exist for health, evaluation, recent assessments, agent briefs, and human decision events.
- [x] The browser can record an explicit human review, approval or decline event against an assessment.

## AI agent

- [x] The agent compares each customer with 1,000 past loans, checks the application, plans with the AI model or rules, runs its tools and creates tasks for the officer.
- [x] The agent's plan and summary are checked; it cannot approve or reject a loan.
- [x] Agent runs, tasks and the summary are saved, and the officer can mark tasks as done.
- [x] Errors are handled: AI unavailable, bad AI answers, missing data file, failed tools, wrong input values.

## Documentation and provenance

- [x] README and product documentation are English-only and document the problem, target users, practical value, agent boundary, architecture, technology plan, MVP path, limitations, and production requirements.
- [x] Mermaid architecture, workflow, and data-contract diagrams have rendered PNG counterparts.
- [x] The UCI Statlog German Credit Data source and reproducible fetch script are documented as research/demo scaffolding only.
- [x] The earlier React/Express/tRPC/Drizzle prototype is archived under `legacy/node-webdev-prototype/`; Django is the active canonical implementation.

## Still open

See `docs/limitations-and-next-steps.md` for the full list.


- [ ] Replace the baseline with lender-owned, legally usable outcome data and define the default label and observation window.
- [ ] Add tenant isolation, authentication, role-based access, encrypted PII handling, retention controls, and security monitoring.
- [ ] Complete calibration, subgroup fairness, stability, drift, reject-inference, approval, rollback, and market-specific compliance validation.
- [ ] Connect approved bureau, KYC, document, policy, notification, billing, and model-registry integrations behind explicit permissions.
- [ ] Enable the user's GitHub connector and connect the exact repository `mawdoo3at` under the user's GitHub account.
