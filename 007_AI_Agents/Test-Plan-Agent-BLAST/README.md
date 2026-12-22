# Jira Test Plan Creator (BLAST)

A single-screen Streamlit app that turns a Jira ticket ID into a structured Markdown test plan. It follows the B.L.A.S.T. protocol and A.N.T. three-layer architecture defined in `BLAST.md`.

## What it does

1. Reads a request such as `create a test plan for KAN-3`.
2. Fetches the Jira ticket with the REST API (summary, description, acceptance criteria, status, priority, type, labels, components, people).
3. Builds a prompt from `templates/test_plan_template.md`.
4. Generates a validated JSON test plan with Groq (`openai/gpt-oss-20b` by default).
5. Renders the plan as Markdown in the chat and offers Markdown/JSON downloads.
6. Saves intermediate artifacts to `.tmp/`.

## Folder map

See `ARCHITECTURE.md` for the full whole-system architecture, request lifecycle, data contracts, and extension guide.

- `architecture/` — Layer 1 SOPs (Jira fetch, generation, UI delivery).
- `orchestrator.py` — Layer 2 navigation (parse, validate, fetch, prompt, LLM, validate, render, save).
- `tools/` — Layer 3 deterministic tools (`fetch_ticket.py`, `build_prompt.py`, `llm_client.py`, `render_plan.py`, `errors.py`).
- `app.py` — Streamlit UI with sidebar connection settings.
- `assets/styles.css` — UI design tokens and component styles.
- `.streamlit/config.toml` — Streamlit theme tokens (light, teal accent, warm neutral canvas).
- `templates/test_plan_template.md` — Prompt template with strict JSON contract.
- `config_store.py` — `.env` seeding plus `config.json` runtime settings.
- `task_plan.md`, `findings.md`, `progress.md`, `LLM.md` — B.L.A.S.T. project memory and constitution.
- `ARCHITECTURE.md` — whole-system architecture, data flow, contracts, extension guide, glossary.

## Setup

```powershell
cd D:\AI_Enterprise\007_AI_Agents\Test-Plan-Agent-BLAST
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create `.env` from `.env.example` (or reuse the existing workspace credentials). `.env` and `config.json` are git-ignored.

## Run

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501.

## CLI checks

```powershell
.venv\Scripts\python.exe tools\fetch_ticket.py KAN-3
.venv\Scripts\python.exe -c "import orchestrator; print(orchestrator.run('create a test plan for KAN-3')['ok'])"
```

## Settings

Settings in the sidebar are saved to `config.json` locally. `.env` provides the initial values. Required keys:

- `JIRA_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`
- `GROQ_API_KEY`, `GROQ_MODEL` (default `openai/gpt-oss-20b`)

## Status

Phases 0–4 are implemented. Phase 5 (automation triggers) is optional and not started.
