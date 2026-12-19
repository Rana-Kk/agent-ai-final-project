# AI-Powered Assignment Review Agent

Evidence-based, multi-agent code review for instructors.

Give the app a student's GitHub repository, the assignment description and the evaluation criteria. A team of five AI agents checks the code against every requirement and criterion and produces a report in which **each finding points to a file and line range that you can verify**. The report is a decision-support aid, **not a grade**: the final evaluation is always the instructor's.

> Final project of **[course name]**, **[group number]**.

## Features

- Reads any public GitHub repository (file tree, README and source files) within a controlled size budget.
- Turns the assignment text and the criteria into a checklist of requirements and evaluation criteria.
- Gives every item one of four statuses (**Met**, **Partially Met**, **Not Met**, **Unclear**) with file and line evidence.
- A verification step checks the evidence against the real code and downgrades unsupported claims to Unclear.
- Treats repository text as untrusted data to resist prompt injection.
- Shows the report on screen, with the cited code, and exports it as PDF and JSON.
- Static analysis only: student code is never executed.

## How it works

```
Instructor input ──► GitHub reader ──► LangGraph workflow (shared state) ──► Evaluation report
(URL, assignment,    (filter, size      Requirement Analysis → Code Review →   (screen, PDF, JSON)
 criteria)            budget, numbered   Requirement Checking → Evaluation →
                      lines)             Verification
```

| # | Agent | Responsibility | Calls Gemini |
|---|-------|----------------|:------------:|
| 1 | Requirement Analysis | Extracts requirements and evaluation criteria from the instructor's texts | yes |
| 2 | Code Review | Assesses code quality, potential issues, strengths and weaknesses | yes |
| 3 | Requirement Checking | Gives each checklist item a status, an explanation and evidence | yes |
| 4 | Evaluation | Merges the results into one report and counts the statuses | no |
| 5 | Verification | Checks every cited file and line range against the real code | no |

A typical analysis makes about four Gemini calls.

## Requirements

- Python 3.10 or newer
- A Gemini API key (free keys are available in Google AI Studio)
- Optional: a GitHub personal access token

## Setup

```bash
git clone https://github.com/Rana-Kk/agent-ai-final-project.git
cd agent-ai-final-project

python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env              # then open .env and add your own keys
```

| Variable | Required | Purpose |
|----------|:--------:|---------|
| `GEMINI_API_KEY` | yes | Your Gemini API key |
| `GITHUB_TOKEN` | no | Raises the GitHub limit from 60 to 5,000 requests per hour; also needed to read a private repository you have access to |
| `GEMINI_MODEL` | no | Use another Gemini model without editing the code |

**Never commit your `.env` file.** It is listed in `.gitignore`, and `.env.example` contains no real values. If a key is ever pushed by mistake, revoke it immediately and create a new one.

## Run

```bash
streamlit run app.py
```

The app opens in your browser (usually at http://localhost:8501).

## Usage

1. Paste the GitHub repository URL.
2. Paste the assignment description.
3. Paste the evaluation criteria.
4. Click **Analyze Assignment**.
5. Read the report. Open any item to see its explanation and the cited code with real line numbers.
6. Download the report as **PDF** or **JSON**.

## Reading the report

| Status | Meaning |
|--------|---------|
| Met | The code fully satisfies every aspect of the item. |
| Partially Met | Part of the item is implemented, or it is implemented with a clear defect. |
| Not Met | The code clearly lacks the required behaviour. |
| Unclear | The code alone is not enough to decide. Uncertainty is never reported as a failure. |

- **Automatic verification notes** list every correction the verification step made, for example evidence that pointed to a file or line that does not exist.
- **Skipped files** are files the AI did not see (too large, over the size budget, or not downloadable), with the reason.
- The overall label ("Fulfilled", "Partially Fulfilled", ...) covers the functional requirements only. Quality criteria are reported separately, so read both parts together.

## Safeguards

- **Numbered code:** source lines are shown to the model as `N: code`, so it cites real line numbers.
- **Evidence required:** `Met` and `Partially Met` need at least one confirmed file and line range; otherwise they become `Unclear`.
- **Untrusted data:** repository text is placed in delimited blocks, and instructions found inside it are ignored.
- **Neutral wording:** the model describes what the code does and does not speculate about intent, effort or copying.
- **Repeatable output:** temperature 0, a JSON response schema, and automatic retries for temporary API errors.
- **Clear errors:** missing or private repositories, empty repositories, GitHub rate limits and missing API keys each give a readable message.

## Configuration

Limits are in `config/settings.py`:

| Setting | Default | Meaning |
|---------|---------|---------|
| `MAX_FILE_SIZE_BYTES` | 100,000 | Largest single file that is read |
| `MAX_TOTAL_SOURCE_BYTES` | 200,000 | Total source code sent to the AI (about 50,000 tokens per call) |
| `MAX_SOURCE_FILES` | 60 | Maximum number of files read |
| `GEMINI_MAX_RETRIES` | 3 | Retries for temporary API errors |

Entry points (for example `Program`, `main`, `app`) and files near the repository root are read first, so the budget removes the least informative files.

## Project structure

```
app.py                  Streamlit interface
app_errors.py           Errors whose messages are shown to the instructor
config/settings.py      Model name, retries and size limits
github/                 GitHub API client, file filter and size budget, repository data
workflow/               LangGraph graph and shared state
agents/                 The five agents
services/               Gemini calls, requirement/criteria/review/checklist services, report and PDF
prompts/                Prompt templates and shared prompt safeguards
models/                 Data classes and Gemini response schemas
ui/report_view.py       Report display
tests/                  Automated tests
scripts/check_gemini.py Quick check that your Gemini key works
```

## Tests

```bash
python -m pytest tests -q
```

The tests run without network access: Gemini and GitHub are replaced by simulated responses. They cover GitHub error handling, the size budget, Gemini retries, the verification rules, the report and PDF output, the interface, and a complete run of the five-agent workflow.

## Limitations

- The review is static, so run-time behaviour is not observed.
- The AI can still misjudge borderline items. Always check the cited evidence.
- Only the files that fit the size budget are analysed, and the code is sent to the model twice (code review and checklist evaluation).
- So far the system has been tested on only a few very small repositories.

## Authors

[Add group member names]
