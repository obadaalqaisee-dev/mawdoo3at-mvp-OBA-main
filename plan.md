# Mawdoo3at implementation plan

## Product scope

Mawdoo3at is a credit-risk decision-support SaaS for credit officers. The MVP focuses on a single journey: enter an applicant profile, receive a transparent default-risk estimate, inspect the strongest drivers, request a grounded AI analyst brief, and record a human decision for auditability.

## Design direction

Three candidate styles were considered: **operational observatory** (0.04), **quiet institutional** (0.08), and **dark quant terminal** (0.06). The selected direction is operational observatory.

The interface uses an off-white canvas, ink navy, and a coral signal color. It feels like a calm control room rather than a generic banking portal. Large numeric signals establish hierarchy; compact evidence rows keep the human reviewer close to the inputs behind the score. Motion is restrained: status chips and bars transition quickly, while the main decision panel remains stable for scanning. Typography uses Inter for dense operational content and a serif display face for the product title to distinguish the brand without sacrificing readability.

Brand essence: **Explainable risk operations for teams that need to move fast without losing the evidence.** Personality: precise, calm, accountable.

## Technical approach

The active canonical implementation uses Python 3.12 and Django 5.2. The serving-time risk engine is intentionally deterministic and transparent. It mirrors feature families found in the UCI Statlog German Credit Data but is clearly labeled as a baseline, not a production-trained model. The optional AI agent receives only the application fields and fixed model output and is instructed to explain rather than decide.

Durable storage uses Django models backed by MySQL through `DATABASE_URL`, with a SQLite fallback for local/demo operation. Assessments and decision events are persisted in the active implementation.

## Project structure

- `risk/templates/risk/dashboard.html`: dashboard shell, intake journey, result review, portfolio, and governance views.
- `risk/engine.py`: validated input contract and explainable baseline scorer.
- `risk/agent.py`: grounded LLM brief with deterministic fallback.
- `risk/views.py` and `risk/urls.py`: Django JSON API for assessments, agent briefs, health, and audit events.
- `risk/models.py` and `risk/migrations/`: durable assessment and decision-event tables.
- `legacy/node-webdev-prototype/`: archived React/Express/tRPC/Drizzle prototype, not the active runtime.
- `data/` and `scripts/`: data provenance and offline fetch workflow.
- `docs/`: product, workflow, architecture, and governance documentation.

## MVP build workflow

1. Keep the UCI fetch script and provenance note versioned.
2. Validate the baseline scorer against a held-out sample before showing any performance number.
3. Replace the baseline with a lender-owned dataset and a reproducible training pipeline.
4. Add calibration, subgroup fairness checks, drift monitoring, and model registry approvals.
5. Add authentication, tenant isolation, role-based access, encrypted PII handling, and retention policies before production use.
6. Integrate bureau/KYC APIs only behind consent, vendor contracts, and explicit policy gates.
