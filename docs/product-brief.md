# Product brief

## 1. Problem, target users, and practical value

### The real problem

Lenders do not only struggle with the mathematical problem of estimating default probability. They struggle with a fragmented operating process. Applicant information arrives in inconsistent formats, analysts spend time recreating the same calculations, model outputs are often too opaque to challenge, and the final human action may not be linked to the evidence that supported it.

Mawdoo3at addresses that operational gap. It provides one review surface where a credit officer can capture an applicant profile, see a fast risk signal, understand the strongest contributors, ask an AI copilot to formulate review questions, and record the final human decision.

### Target users

The first target segment is small and mid-sized lenders that need a professional credit-operations layer without buying a full core-lending replacement. The user roles are:

- Credit analysts who need a repeatable first-pass assessment.
- Underwriting leads who manage exceptions and approve overrides.
- Risk managers who monitor portfolio mix and model behavior.
- Lending operations teams who need standardized intake and audit events.
- Compliance and model-risk teams who need provenance, limitations, and a documented human-control boundary.

### Practical value

The value proposition is operational and measurable: shorter time to first review, fewer undocumented decisions, more consistent escalation, and a clearer handoff between model evidence and human judgment. A production deployment should measure time-to-decision, review quality, override rates, calibration, stability, customer outcomes, and fairness metrics rather than relying on accuracy alone.

## 2. AI agent capabilities

### Tasks

The AI Agent can:

1. Read a structured application and the fixed risk-engine output.
2. Summarize the risk profile in plain language.
3. Identify the top model drivers and translate them into review questions.
4. Suggest a policy-safe next step such as requesting verification or routing to senior review.
5. Explain uncertainty and governance boundaries.
6. Produce a concise analyst brief suitable for a review record.
7. Later, call approved tools for policy retrieval, document completeness checks, KYC status, affordability calculations, notifications, and portfolio monitoring.

### Decisions it can make

The Agent may decide how to structure its explanation, which questions are most relevant, and which permitted workflow tool to call. It must not make the final lending decision, change the numeric model result, infer sensitive attributes, or bypass a human authorization step.

### Automatic operations

The MVP automatically validates fields, runs the deterministic scorer, maps the score to a workflow band, stores the assessment when the database is available, and appends a creation event. The AI brief is explicitly invoked by the reviewer so the LLM is not an invisible part of the decision path.

### Why it is not a traditional chatbot

A traditional chatbot is primarily a conversational interface. Mawdoo3at is a workflow system with a scoring engine, policy thresholds, structured contracts, durable assessment records, audit events, and tool permissions. The Agent is grounded in known application fields and a fixed model result. It is designed to reduce analyst work while preserving the evidence and human accountability required by a high-impact domain.

## 3. MVP scope and acceptance criteria

The MVP is complete when a user can:

- Open the dashboard and understand the product value within one screen.
- Start a new assessment and enter the applicant profile.
- Receive a risk score, probability-of-default estimate, risk band, confidence, and recommended workflow.
- Inspect ordered positive and negative feature contributions.
- Ask for an AI analyst brief and see whether the response came from the LLM or deterministic fallback.
- Record approve, review, or decline as a human event.
- Navigate to a portfolio log and governance page.
- Read the model, data, architecture, and limitations documentation.

## 4. First implementation path beyond the demo

The first commercial pilot should begin with one lender, one product line, and one clearly defined outcome label. Import historical applications and realized repayment outcomes through a governed data contract. Train an offline candidate model, validate it by time, calibrate it, compare it with the lender’s existing policy, and put it through a documented approval gate. Only then should the online scoring path replace the baseline. The Agent should initially remain read-only and explanation-only.
