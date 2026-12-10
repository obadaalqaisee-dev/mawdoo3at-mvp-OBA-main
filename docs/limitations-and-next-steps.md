# Current limitations and remaining work

This page lists what the system can do today, what it cannot do yet, and the work that is still open.
It describes the code in this repository as it is now.

## What works today

| Part | What it does | Where |
|---|---|---|
| Risk score | Fixed rules turn 10 fields into a score from 5 to 95, a risk level and a chance of non-payment. | `risk/engine.py` |
| Data source | 1,000 past German loans with their results. The agent compares each customer with the 50 most similar loans. | `data/processed/past_loans.csv`, `risk/data_source.py` |
| AI agent | Reads the case, checks it, plans the next steps, runs its tools and writes a summary. It never approves or rejects. | `risk/workflow.py`, `risk/agent.py` |
| Agent tools | Ask for documents, send to a senior reviewer, try a smaller loan or a shorter duration, prepare the approval checklist. | `risk/workflow.py` (`TOOLS`) |
| AI model | `llama-3.3-70b-versatile` (set by `LLM_MODEL`) through Groq's free OpenAI-compatible API. It chooses tools and writes the summary. Every answer is checked. | `risk/agent.py` (`call_llm`) |
| API | Evaluate, run the agent, mark a task done, record a decision, recent assessments, health. | `risk/urls.py` |
| Error handling | Ready summary and rules plan when the AI fails, checks on AI answers, limits on all numbers, the agent continues if the data file is missing, clear messages on the page. | `risk/agent.py`, `risk/workflow.py`, `risk/views.py`, `risk/static/risk/js/app.js` |
| Records | Assessments, agent runs (steps, summary, similar loans), agent tasks and decision events are saved. | `risk/models.py` |
| Tests | 24 automatic tests. | `risk/tests.py` |

## Limitations

### Data and score
- The score points are written by hand. They are not learned from data.
- The score is cautious: a "low" result can still show up to about 30% chance of non-payment, while similar past loans often failed less. The agent shows this when it happens.
- Age is part of the score (customers under 25 get more points). Age is not sent to the AI model.
- The past loans are from Germany in 1973–1975. They are useful for development, not for real decisions. Banks refused to give us local data.
- Check the licence on the UCI page before sharing the data file.

### AI agent
- The AI model works only where a Groq key is set (`LLM_API_URL`, `LLM_API_KEY`, optional `LLM_MODEL`; free key from https://console.groq.com/keys). Without it, the agent plans with rules and writes the ready summary.
- The AI planner and summary were tested with simulated answers, not with the live model.
- The checks on AI answers look for common English phrases. Unusual wording could pass. The real score is always shown next to the text.
- The tools create tasks for the officer. They do not send emails or messages to the customer, and they do not read uploaded documents.
- When the AI model is used, it is asked twice per run (plan and summary). If it does not answer, the run can take up to 12 seconds before the rules take over.

### Application
- There is no login. Every decision is saved as "credit-officer", and tasks are not given to named people.
- Decision events can still be changed directly in the database.
- The numbers on the Overview and Portfolio cards (for example 1,284 applications) are sample numbers, not real data.
- The Docker image uses Django's development server (`runserver --insecure`). A production server such as Gunicorn is still needed.
- The scripts in `package.json` use Linux paths (`.venv/bin/python`). On Windows, use `setup.bat`, `run.bat` and `test.bat` instead.

## Remaining work (in order)

1. Learn the score points from data and set the risk levels from real results.
2. Remove age from the score, or show that it is fair and allowed.
3. Add login and roles (analyst, senior reviewer), and give each task to a person.
4. Test the agent with the live AI model and measure how often its answers are refused.
5. Let the agent read uploaded documents (for example income proof) and close tasks when the document arrives.
6. Replace the sample numbers on the Overview and Portfolio pages with numbers from the database.
7. Use a production web server and protect saved decisions from changes.
8. Get real, anonymous loan data from a lender.
