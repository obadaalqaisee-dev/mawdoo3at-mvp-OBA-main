# Mawdoo3at — an AI agent for credit-risk assessment

Mawdoo3at helps a bank officer assess a loan application. It gives a risk score with its reasons, an AI agent checks the case and creates tasks, and the officer makes the decision. The interface works in Arabic and English.

> **Student project.** The data is old (Germany, 1973–1975). Do not use it for real lending decisions.

## Run it on Windows

1. Install Python 3.10 or newer from https://www.python.org/downloads/ and tick **"Add python.exe to PATH"**.
2. Download the project (**Code → Download ZIP**) and extract it.
3. Double-click **`setup.bat`** once. It asks you to choose a username and password.
4. Double-click **`run.bat`**. The app opens at http://127.0.0.1:8000/ .

Updating from an older version? Run `setup.bat` again. `test.bat` runs the automatic tests.

## Run it on Linux or macOS

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py first_user
.venv/bin/python manage.py runserver
```

Add more officers with `python manage.py createsuperuser`.

## Turn on the AI model (optional)

Without a key the agent works with rules. To use the AI model:

1. Get a free key from https://console.groq.com/keys .
2. Copy `.env.example` to `.env`, remove the `#` before the three `LLM_` lines and write your key.
3. Test it with 3 cases in each language (on Windows, use `.venv\Scripts\python`):

```bash
.venv/bin/python manage.py test_ai
```

## How it works

![Architecture](docs/architecture.png)

1. **Score** (`risk/engine.py`): 6 facts give points. The score is the estimated number of customers out of 100 who do not repay. Up to 20 is low, up to 45 is medium, more is high.
2. **Agent** (`risk/workflow.py`):
   - reads the application and compares it with the 50 closest past loans,
   - checks it with rules,
   - plans with the AI model; rules check the plan and the rules' own steps are always kept,
   - runs its tools: ask for documents, send to a senior reviewer, suggest safer terms, prepare the checklist,
   - writes a summary.
3. **Decision**: the officer approves or declines once. The decision log keeps the username.

The agent never approves or rejects a loan. The customer's name and reference are never sent to the AI model.

## How the score was made

`scripts/train_score.py` learns the points from the 1,000 past loans (logistic regression) and writes `risk/weights.json`. Results on loans the model did not see (5-fold cross-validation):

| Level | Loans | Expected not repaid | Actually not repaid |
|---|---|---|---|
| Low | 388 | 11% | 11% |
| Medium | 361 | 32% | 30% |
| High | 251 | 59% | 59% |

Ranking quality (AUC) is 0.77; the old hand-written points had 0.73 on the same loans. **Age was removed** from the form and the score.

## API

All need a login except `health`.

| Endpoint | Use |
|---|---|
| `GET /api/health` | Is the app running? |
| `GET /api/assessments/recent` | Last 50 assessments and totals |
| `POST /api/assessments/evaluate` | Score a new application |
| `GET /api/assessments/<id>` | Open a saved assessment |
| `POST /api/assessments/<id>/events` | Ask for review, approve or decline |
| `POST /api/agent/run/<id>` | Run the agent |
| `POST /api/agent/tasks/<id>/done` | Finish a task |

## Run it with Docker

```bash
docker build -t mawdoo3at .
docker run -p 3000:3000 -v mawdoo3at:/data -e DJANGO_SECRET_KEY=a-long-random-text -e DJANGO_SUPERUSER_USERNAME=officer -e DJANGO_SUPERUSER_PASSWORD=choose-a-password mawdoo3at
```

For a public server, also set the last lines of `.env.example`.

## More

- [Limitations](docs/limitations-and-next-steps.md) · [Model and data notes](docs/model-governance.md) · [Product brief](docs/product-brief.md) · [Data](data/README.md)
- All Arabic texts are in `risk/texts.py`.
- `legacy/`, `plan.md`, `TODO.md` and the Node files (`package.json` and similar) are from earlier versions. The app does not use them.
