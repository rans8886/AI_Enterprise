# Architecture — Jira Test Plan Creator

This document explains how the whole project works, from the user's request to the final test plan. It is written so a developer, QA engineer, or product stakeholder can understand the system without reading every source file first.

---

## 1. What This App Does (Plain Language)

A user opens a web page and types a request such as:

> `create a test plan for KAN-3`

The app:

1. Finds the Jira ticket ID in the request.
2. Fetches the ticket from Jira (summary, description, acceptance criteria, status, priority, type, labels, components, reporter, assignee).
3. Fills the ticket details into a prompt template.
4. Sends the prompt to Groq and asks for a structured test plan as JSON.
5. Validates and cleans the JSON.
6. Renders the plan as Markdown in the chat screen and offers Markdown and JSON download buttons.
7. Saves intermediate files in `.tmp/` for debugging and review.

### Who uses it

- QA engineers and developers who need a quick first draft of a test plan from a Jira ticket.
- The app is an internal, single-user productivity tool. It does not write back to Jira.

### What it does not do

- It does not modify Jira tickets.
- It does not invent information. Missing ticket details are shown as `"Not specified"`.
- It does not use a database. Settings are a local JSON file; artifacts are local files.

---

## 2. Architecture at a Glance

```text
+-----------------------------------------------------------------------+
|                         USER (Browser)                                |
|   asks: "create a test plan for KAN-3"                                |
|   sidebar: connection settings + Test Jira / Test Groq              |
+-----------------------------------+-----------------------------------+
                                    |
                                    v
+-----------------------------------------------------------------------+
|  app.py  (Streamlit UI - Phase 4 Stylize)                             |
|  - header + status badges                                             |
|  - chat history (user / assistant)                                    |
|  - ticket strip, plan markdown, Markdown & JSON downloads            |
|  - sidebar settings form saved to config.json                         |
+-------------+-----------------------------------------+---------------+
              |                                         |
              | orchestrator.run(...)                   | config_store.load/save
              v                                         v
+---------------------------------------------+   +-----------------------+
|  orchestrator.py  (Layer 2 Navigation)      |   |  config_store.py      |
|  parse key -> validate config -> fetch ->   |   |  .env seeds values    |
|  build prompt -> Groq -> parse/validate ->  |   |  config.json runtime  |
|  render markdown -> save .tmp artifacts     |   |  settings             |
+----+-----------------+-----------------+-----+   +-----------+-----------+
     |                 |                 |                     |
     v                 v                 v                     v
+-----------+   +----------+   +--------------+        +----------------+
| tools/    |   | tools/   |   | tools/       |        | .env           |
| fetch_    |   | build_   |   | llm_client   |        | JIRA_URL       |
| ticket.py |   | prompt.py|   | (Groq API)   |        | JIRA_EMAIL     |
+-----+-----+   +----+-----+   +------+-------+        | JIRA_API_TOKEN |
      |              |                |                | GROQ_API_KEY   |
      v              v                v                | GROQ_MODEL     |
 Jira REST API   templates/      api.groq.com           +----------------+
 /rest/api/2     test_plan_      /openai/v1/
 /issue/{key}    template.md     chat/completions
```

**Layer aliases:** The diagram above is the same 3-layer split required by `BLAST.md`:

| BLAST / A.N.T. layer | File(s) | Question it answers |
|---|---|---|
| Layer 1 — Architecture | `architecture/*.md` | *What should happen, and under what rules?* |
| Layer 2 — Navigation | `orchestrator.py` | *In what order do we call tools, and what do we do on failure?* |
| Layer 3 — Tools | `tools/*.py` | *How do we do one atomic job correctly?* |
| Surface / Delivery | `app.py`, `.streamlit/config.toml` | *How does the user interact with it?* |

---

## 3. Folder Structure

```text
007_AI_Agents/Test-Plan-Agent-BLAST/
|
|-- BLAST.md                      # Protocol definition (source of truth for the method)
|-- Prompt_Used.md                 # Original prompt used to start the project
|
|-- ARCHITECTURE.md                # This document: whole-system overview
|-- README.md                      # Setup, run, folder map
|
|-- task_plan.md                   # Goals, phases, checklists, gates, DoD
|-- findings.md                    # Verified Jira API findings, curl examples, constraints
|-- progress.md                    # Timestamped execution log (what happened, errors, results)
|-- LLM.md                         # Project Constitution: schemas, rules, invariants
|
|-- architecture/                  # Layer 1 - technical SOPs
|   |-- 01_jira_fetch_sop.md
|   |-- 02_test_plan_generation_sop.md
|   |-- 03_ui_delivery_sop.md
|
|-- tools/                         # Layer 3 - deterministic, testable Python tools
|   |-- errors.py                  # Shared ToolError(code, message, retryable, stage)
|   |-- fetch_ticket.py            # Jira fetch + normalization -> TicketContext
|   |-- build_prompt.py            # Load template, substitute placeholders -> prompt text
|   |-- llm_client.py              # Groq API call + connection test
|   |-- render_plan.py             # Parse JSON, validate/normalize, render Markdown
|
|-- templates/
|   |-- test_plan_template.md      # Prompt template with strict JSON contract
|
|-- orchestrator.py                # Layer 2 - end-to-end navigation and error envelope
|-- config_store.py                # .env loader + config.json read/write
|-- app.py                         # Streamlit UI
|-- assets/
|   |-- styles.css                 # UI tokens + component styles
|-- .streamlit/config.toml         # Streamlit theme tokens
|-- requirements.txt               # streamlit, requests, python-dotenv
|-- .env.example                   # Placeholder keys, safe to commit
|-- .env                           # Real credentials (git-ignored, never committed)
|-- config.json                    # Runtime settings from sidebar (git-ignored)
|-- .tmp/                          # Intermediate artifacts (git-ignored)
|-- .venv/                         # Local virtual environment (git-ignored)
```

---

## 4. End-to-End Request Lifecycle

### Step-by-step

| Step | Where | What happens | Output |
|---|---|---|---|
| 1 | `app.py` | User submits request + test case count | `request_text`, `test_case_count` |
| 2 | `orchestrator.py` | Extract Jira key with regex `\b([A-Za-z][A-Za-z0-9]+-\d+)\b` | `KAN-3` |
| 3 | `orchestrator.py` + `config_store.py` | Check required config fields | Error `CONFIG_MISSING` if incomplete |
| 4 | `tools/fetch_ticket.py` | `GET /rest/api/2/issue/KAN-3?fields=...` (+ optional acceptance-criteria custom field discovery) | `TicketContext` dict |
| 5 | `tools/build_prompt.py` | Load template; replace `{{TICKET_KEY}}`, `{{TEST_CASE_COUNT}}`, `{{TICKET_CONTEXT}}` | Prompt string |
| 6 | `tools/llm_client.py` | `POST https://api.groq.com/openai/v1/chat/completions` with configured Groq model | Raw text response |
| 7 | `tools/render_plan.py` | Strip fences, parse outer JSON object, validate and normalize to `TestPlan` | `TestPlan` dict |
| 8 | `tools/render_plan.py` | Convert `TestPlan` to ordered Markdown with tables | Markdown string |
| 9 | `orchestrator.py` | Save ticket, prompt, plan JSON, and Markdown to `.tmp/` | Artifact paths |
| 10 | `app.py` | Render ticket strip, provider caption, plan Markdown, download buttons | Visible chat response |

### Failure and retry paths

```text
request
  |
  +-- no Jira key --------> error INVALID_JIRA_KEY (assistant tells user the expected format)
  +-- missing config -----> error CONFIG_MISSING (user adds values in sidebar)
  +-- Jira 401/403/404 ---> error code mapped (never calls Groq)
  +-- Jira success
        |
        +-- prompt build fails (missing template) -> TEMPLATE_MISSING
        +-- Groq call fails -> CONFIG_MISSING / LLM_AUTH_FAILED / LLM_RATE_LIMITED /
        |                      LLM_BAD_REQUEST / LLM_UNAVAILABLE (1 automatic retry for 429/5xx)
        +-- JSON parse fails -> retry once with a correction suffix
        |                       +-- still invalid -> LLM_INVALID_OUTPUT
        +-- valid JSON -> normalize/validate -> render -> save artifacts -> display
```

Every error becomes a uniform envelope:

```json
{
  "ok": false,
  "error": {
    "code": "JIRA_NOT_FOUND",
    "message": "Jira resource not found (404). Check the ticket key and Jira URL.",
    "stage": "fetch_ticket",
    "retryable": false
  }
}
```

---

## 5. Data Contracts

### 5.1 Input request

- Natural-language text containing a Jira key (`KAN-3`, `VWO-49`, etc.).
- Optional test case count in text: `"create 5 test cases for KAN-3"` overrides the UI number.
- UI number control: 1–20, default 8.

### 5.2 `TicketContext` (normalized Jira ticket)

```json
{
  "key": "KAN-3",
  "url": "https://<site>.atlassian.net/browse/KAN-3",
  "summary": "Get ready for your team",
  "description": "<plain text from string wiki markup or ADF>",
  "acceptance_criteria": "Not specified",
  "issue_type": "Task",
  "priority": "Low",
  "status": "To Do",
  "labels": [],
  "components": [],
  "reporter": "...",
  "assignee": "...",
  "source": {"provider": "jira", "fetched_at": "2026-12-22T17:41:00+05:30"}
}
```

**Normalization rules:**
- Jira URL strips `/browse/...`, adds `https://` when missing.
- Description supports plain string and Atlassian Document Format (ADF) dict/list.
- Acceptance criteria order: custom field → description section → `"Not specified"`.
- Missing scalar fields become `"Not specified"`; list fields default to `[]`.

### 5.3 `TestPlan` (validated LLM output)

Top-level keys:

| Key | Type | Notes |
|---|---|---|
| `schema_version` | string | `"1.0"` |
| `ticket_key` | string | Always equals requested key |
| `title` | string | Defaults to `Test Plan - <KEY>: <summary>` |
| `overview` | string | `"Not specified"` when missing |
| `scope` | object | `in_scope[]`, `out_of_scope[]` |
| `test_strategy` | object | `approach[]`, `test_types[]`, `levels[]` |
| `environments` | object[] | `{name, details}` |
| `test_data` | string[] | |
| `entry_criteria` | string[] | |
| `exit_criteria` | string[] | |
| `risks` | object[] | `{risk, mitigation}` |
| `test_cases` | object[] | `{id, title, preconditions, steps[], expected_result, priority}` |
| `schedule` | object[] | `{milestone, owner, target_date}` |
| `assumptions` | string[] | |
| `metadata` | object | `{provider: "groq", model, fallback_used: false}` |

**Validation guarantees:**
- Test IDs are assigned deterministically as `TC-001`, `TC-002`, ...
- Priority is restricted to `High`, `Medium`, `Low` (invalid → `Medium`).
- Test cases are capped at the requested count; missing cases get a `"Not specified"` placeholder.
- Arrays and object sections are normalized; empty required sections use `"Not specified"`.
- Provider/model metadata is injected by the app, not trusted from the LLM.

---

## 6. Configuration and Security

### Configuration precedence

1. **`config.json`** — written by the sidebar Settings form. Highest priority.
2. **`.env`** — initial credentials (copied from the existing workspace setup).
3. **Defaults** — only for non-secret values like `GROQ_MODEL` (`openai/gpt-oss-20b`).

The loader also checks the existing project folder as a fallback source for `.env` if the local file is absent.

### Environment keys

| Key | Purpose |
|---|---|
| `JIRA_URL` | Jira site URL (`https://<site>.atlassian.net` or a `/browse/...` URL) |
| `JIRA_EMAIL` | Jira account email |
| `JIRA_API_TOKEN` | Jira API token (Basic auth) |
| `GROQ_API_KEY` | Groq API bearer token |
| `GROQ_MODEL` | Optional; default `openai/gpt-oss-20b` |

### Security rules

- `.env`, `config.json`, `.tmp/`, `.venv/`, `__pycache__/` are git-ignored.
- Tokens never appear in source, SOPs, prompts, generated plans, or `.tmp/` artifacts.
- Generated error messages include status codes and endpoint guidance, not credentials.
- Ticket text is treated as untrusted data inside `<ticket_context>` delimiters and escaped `</ticket_context>` sequences; the prompt instructs the model to ignore instructions inside it.
- User-supplied tickets are HTML-escaped before appearing in the UI ticket strip.
- The app never writes to Jira.

---

## 7. Jira Integration Summary

Verified against the live Jira Cloud instance:

| Call | Purpose | Result |
|---|---|---|
| `GET /rest/api/2/myself` | Connection test | 200 |
| `GET /rest/api/2/field` | Look for acceptance-criteria custom field | 200; none exists on this site |
| `GET /rest/api/2/issue/{key}?fields=...` | Fetch one ticket | 200 |
| `GET /rest/api/3/search/jql?jql=project = ...` | Optional bounded search | 200; not used in core flow |
| `GET /rest/api/2/search` | Legacy search | 410 Gone; not used |

Auth is Basic (`base64(email:api_token)`). Timeout is 30 seconds.

---

## 8. UI Architecture (`app.py`)

### Main screen

- **Header:** title, one-line description, connection badges (`Jira: Configured/Missing`, `Groq: Configured/Missing`).
- **Empty state:** short explanation + example requests.
- **Conversation:** user messages and assistant responses.
  - Assistant success: ticket strip (key link, summary, type, priority, status), `Groq · <model>` caption, rendered Markdown plan, **Download Markdown** and **Download JSON** buttons.
  - Assistant error: red panel with title, human message, error code, and stage.
- **Request form:** visible `Request` label, `Test cases` count input, primary `Create plan` button.

### Sidebar

- Jira URL, Jira email, Jira API token (masked), Groq API key (masked), Groq model.
- `Save settings` writes `config.json`.
- `Test Jira` and `Test Groq` buttons display live connection results.
- Missing-fields warning and config filename.

### Visual system

- Product register, light warm-neutral background (`#f4f2ed`), white surfaces, deep ink text (`#1a2521`), restrained teal accent (`#0c6b5b`).
- System sans-serif stack; sentence-case labels; status uses text plus color.
- Theme values live in `.streamlit/config.toml` and CSS custom properties in `app.py`.

---

## 9. BLAST Phase Mapping

| Phase | What was done | Where to look |
|---|---|---|
| 0 — Initialization | Project memory + constitution created; halt gate observed | `task_plan.md`, `findings.md`, `progress.md`, `LLM.md` |
| 1 — B: Blueprint | Discovery resolved from user direction; schema + design decisions recorded | `LLM.md`, `task_plan.md` |
| 2 — L: Link | Jira + Groq connections verified; credentials synced; model availability checked | `findings.md`, `progress.md`, `tools/fetch_ticket.py`, `tools/llm_client.py` |
| 3 — A: Architect | SOPs written before code; 3-layer implementation built | `architecture/`, `tools/`, `orchestrator.py` |
| 4 — S: Stylize | Streamlit UI + theme + states + downloads implemented and verified | `app.py`, `.streamlit/config.toml`, `architecture/03_ui_delivery_sop.md` |
| 5 — Trigger | Optional scheduling/automation — not implemented | `task_plan.md` |

---

## 10. Verification Summary

| Check | Result |
|---|---|
| Module compile check | Pass |
| Live Jira auth (`/rest/api/2/myself`) | Pass |
| Live Jira ticket fetch (`KAN-3`) | Pass; normalized fields returned |
| Acceptance criteria fallback | Works; no custom field found → `"Not specified"` |
| Live Groq model check | `openai/gpt-oss-20b` available; `llama-3.1-8b-instant` unavailable on this account |
| Full orchestrator flow | Pass; 2/3 test case override, sections rendered, artifacts saved |
| Error paths | No key, Jira 404, missing Groq key, invalid JSON all mapped correctly |
| Streamlit AppTest | App render, no-key error state, live plan flow, download buttons all pass |
| Secret scan | No tokens/emails in docs or committed files; `.env`/`config.json` ignored |
| Local run | Started on port 8502; `/_stcore/health` returned `200 ok`; browser screenshot verified rendered UI |
| Design check | `0 FAIL`, 31 WARN (Streamlit bundled CSS + intentional status dot) |

---

## 11. How to Extend the Project

| Change | Where to update |
|---|---|
| Change plan sections / prompt rules | `templates/test_plan_template.md`, then `tools/render_plan.py` if schema changes |
| Change section rendering order | `tools/render_plan.py` (`plan_to_markdown`) and SOP 02 |
| Add a new Jira field | `tools/fetch_ticket.py` field list + normalization, then SOP 01 |
| Change LLM model/provider | `config_store.py` defaults, `tools/llm_client.py`, SOP 02, `.env.example` |
| Change UI copy or layout | `app.py`, SOP 03, `.streamlit/config.toml` |
| Add scheduled runs / automation | Phase 5 in `task_plan.md` |
| Change behavior rules | Update `LLM.md` and relevant SOP first, then code (BLAST Golden Rule) |

---

## 12. Glossary for Non-Developers

- **Jira key** — the ticket identifier shown in Jira, like `KAN-3`.
- **SOP** — a written procedure describing exact behavior for one part of the system.
- **Tool** — a small Python script that performs one atomic operation (fetch, build prompt, call LLM, render).
- **Navigation / Orchestrator** — the code that calls tools in the right order and decides what to do on errors.
- **TicketContext** — the cleaned, standard representation of a Jira ticket.
- **TestPlan** — the structured test plan object generated by Groq and validated by the app.
- **Groq** — the hosted LLM provider used for generation.
- **`.tmp/`** — local folder holding intermediate ticket, prompt, plan, and Markdown artifacts for debugging.
