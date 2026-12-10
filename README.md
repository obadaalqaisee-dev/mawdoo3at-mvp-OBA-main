# Mawdoo3at Credit Risk Intelligence

# Mawdoo3at — Credit Risk Intelligence

Mawdoo3at is a SaaS decision-support workspace for credit teams. It turns a structured loan application into a transparent default-risk signal, shows the evidence behind that signal, gives a grounded AI analyst brief, and records the human decision path.

> **Important:** This repository contains a working MVP and an explainable baseline model. It is not a regulated credit-decision system. Do not use it to approve or decline real applicants until the model, data, security, compliance, and governance controls have been independently validated.

## Why this product exists

Credit officers lose time moving between intake forms, spreadsheets, model outputs, and review notes. A score without evidence is difficult to challenge, audit, or explain to a customer. Mawdoo3at is designed around the practical problem: make the first risk assessment fast while keeping the assumptions, drivers, recommended action, and human override visible.

The primary users are credit analysts, underwriting leads, risk managers, and lending operations teams at banks, fintech lenders, and finance companies. The system helps them triage applications, identify cases that need more evidence, standardize review notes, and build a durable decision trail.

## What the MVP does

- Captures a structured applicant profile in a responsive credit-officer workspace.
- Runs a deterministic, transparent baseline scorer with a probability-of-default estimate, risk band, confidence, and feature contributions.
- Recommends an operational workflow: approve with standard checks, route to manual review, or decline/restructure.
- Runs an AI agent on every assessment. The agent compares the customer with 1,000 past loans, checks the application, plans the next steps (with the AI model or with rules), and creates tasks for the officer: ask for documents, send to a senior reviewer, try safer terms, or prepare the approval checklist. It never approves or rejects.
- Generates an AI analyst brief grounded in the fixed model output, with a ready summary when the AI model is not available.
- Records human review, approval and decline events, agent tasks and agent runs for auditability.
- Persists assessments and decision events through Django models, with SQLite fallback locally and MySQL support through `DATABASE_URL`.
- Includes Mermaid workflow, architecture, and data-contract diagrams in `docs/`.
- Includes a reproducible fetch script for the public UCI Statlog German Credit Data source.

## Product questions answered

### The real problem

The real problem is not simply “predict default.” It is the combination of slow intake, opaque model outputs, inconsistent analyst reasoning, and weak audit trails. A lender needs a repeatable way to decide what evidence is missing, which applications need senior review, and how the final human decision relates to the model signal.

### Target users

- **Credit analysts:** need a fast, explainable first pass and clear follow-up questions.
- **Underwriting leads:** need consistent review queues and evidence-backed overrides.
- **Risk managers:** need portfolio-level visibility, model versioning, and governance controls.
- **Lending operations:** need a standardized intake workflow and durable decision events.
- **Compliance and model-risk teams:** need provenance, limitations, human oversight, and a clear path to validation.

### How the system creates practical value

Mawdoo3at reduces time spent assembling a decision packet, exposes the strongest modeled drivers, and keeps the human action attached to the assessment. That supports faster triage, more consistent reviews, and easier retrospective analysis. The commercial value is strongest when the product is connected to a lender’s own approved data, policies, and systems of record.

## AI agent capabilities

The agent (`risk/workflow.py`) works in five steps for every assessment:

1. **Observe:** read the application and the fixed score.
2. **Look up data:** find the 50 most similar past loans in `data/processed/past_loans.csv` and how many were not repaid.
3. **Check:** rules find the points that need attention (short employment, high installment, low savings, past payment problems, many loans, risk level, past loans that failed more often than the score expects).
4. **Plan:** the AI model chooses tools from a fixed list. Its plan is checked, and the rules plan is always kept as a safety floor. Without the AI model, the rules plan is used.
5. **Act and report:** run the tools, save the tasks for the officer, and write the summary.

Tools: `request_documents`, `route_to_senior_review`, `suggest_safer_terms`, `prepare_approval_checklist`. API: `POST /api/agent/run/<assessment_id>` and `POST /api/agent/tasks/<task_id>/done`.

See [`docs/limitations-and-next-steps.md`](docs/limitations-and-next-steps.md) for what the agent cannot do yet.

The agent should not silently make final lending decisions, invent applicant facts, use protected attributes as a proxy, bypass policy, or write back an approval without a human authorization step. This is the central difference from a traditional chatbot: Mawdoo3at is a grounded workflow agent connected to a scoring engine, policy guardrails, structured data, audit events, and external tools with explicit permissions.

## Architecture

```mermaid
flowchart LR
  Officer[Credit officer] --> UI[Django templates + JavaScript]
  UI --> API[Django JSON endpoints]
  API --> Engine[Transparent risk engine]
  API --> Agent[Credit agent]
  Agent --> LLM[Built-in LLM service]
  API --> DB[(SQLite / MySQL via Django ORM)]
  API --> Audit[(Decision event log)]
  Engine --> Result[Score + drivers + policy workflow]
  Result --> UI
  Agent --> UI
```

The full diagrams are available in [`docs/architecture.mmd`](docs/architecture.mmd), [`docs/system-workflow.mmd`](docs/system-workflow.mmd), and [`docs/data-contracts.mmd`](docs/data-contracts.mmd).

## Technology plan

- **Application:** Python 3.12, Django 5.2, server-rendered templates, and progressive JavaScript/CSS.
- **Backend:** Django JSON endpoints with explicit validation, persistence, audit events, and a health route.
- **Database:** SQLite fallback for local/demo operation and MySQL-compatible managed database through `DATABASE_URL`, using PyMySQL and TLS options.
- **Risk model:** explainable Python baseline for the MVP; production target is a reproducible training/evaluation pipeline with calibrated probabilities and model registry controls.
- **AI agent:** server-side LLM invocation through Groq's free OpenAI-compatible API (default model `llama-3.3-70b-versatile`, set by `LLM_MODEL`) when configured, with deterministic fallback behavior when the LLM is unavailable.
- **Data:** UCI Statlog German Credit Data for research scaffolding only. Production training data must be lender-owned, legally usable, consented where required, de-identified, and representative of the intended population.
- **Future integrations:** credit bureau/KYC providers, document extraction, policy retrieval, notifications, identity and tenant management, billing, and monitoring APIs.

## Local development

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
pnpm dev
```

The initialized Webdev project expects the application to listen on the configured `PORT` (3000 by default). Run type checks and tests with:

```bash
pnpm check
pnpm test
pnpm build
```

To fetch the public research archive for offline development:

```bash
python3 scripts/fetch_uci_credit.py
```

The fetch script writes the archive and a provenance record under `data/raw/`. It is deliberately not called by the request-serving path.

The agent's data source, `data/processed/past_loans.csv`, is built from the corrected South German Credit data:

```bash
python3 scripts/prepare_loans_data.py
```

### Running on Windows

1. Install Python 3.10 or newer from https://www.python.org/downloads/ and tick **"Add python.exe to PATH"** during installation.
2. Download the project (GitHub: **Code → Download ZIP**) and extract it.
3. Double-click **`setup.bat`** once. It creates `.venv`, installs the requirements and creates the database.
4. Double-click **`run.bat`**. The app opens at http://127.0.0.1:8000/ . Keep the window open; press `Ctrl+C` to stop.
5. Optional: double-click **`test.bat`** to run the automatic tests.

To use the AI model, get a free key from https://console.groq.com/keys, copy `.env.example` to `.env` and set `LLM_API_URL=https://api.groq.com/openai/v1`, `LLM_API_KEY` (your Groq key) and optionally `LLM_MODEL` (default `llama-3.3-70b-versatile`); `run.bat` reads it. Without them the agent still works with its rules and ready summary.

The same steps by hand in Command Prompt:

```bat
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py runserver 127.0.0.1:8000
```

The `pnpm` scripts in `package.json` use Linux/macOS paths; on Windows use the `.bat` files above.

## Database setup

The active Django schema includes `assessments` and `decision_events`. Apply it with:

```bash
pnpm db:migrate
```

Development and production share the managed database contract. Treat schema changes and seed writes as durable changes, and never place credentials in source control.

## Model limitations and production path

The UCI dataset is historical and small. UCI reports 1,000 instances, 20 features, no missing values, a binary good/bad target, and a cost matrix that penalizes false acceptance of a bad customer more heavily than false rejection of a good customer. It is useful for a teaching/demo baseline, not for claiming current lender performance.

Before production, the team must define the default label and outcome window, use lender-owned outcomes, prevent leakage, split data by time where appropriate, calibrate probabilities, test subgroup performance, monitor drift, document reject inference, add approval and rollback controls, and complete market-specific legal/compliance review. See [`docs/product-brief.md`](docs/product-brief.md) and [`docs/model-governance.md`](docs/model-governance.md).

## References

- [1]: https://archive.ics.uci.edu/dataset/144/statlog%2Bgerman%2Bcredit%2Bdata "UCI Statlog German Credit Data"
- [2]: https://www.nist.gov/itl/ai-risk-management-framework "NIST AI Risk Management Framework"
- [3]: https://www.eba.europa.eu/activities/single-rulebook/regulatory-activities/credit-risk/guidelines-application-definition-default "European Banking Authority definition of default guidance"

## License

The application code is released under the MIT license. The UCI dataset has its own attribution and license terms; see the source record before redistribution.

## Repository history and implementation transition

The active canonical implementation is the Django application in `config/`, `risk/`, `manage.py`, and `requirements.txt`. The earlier React/Express/tRPC/Drizzle prototype is retained under `legacy/node-webdev-prototype/` as an implementation reference; it is not the runtime used by this project.
