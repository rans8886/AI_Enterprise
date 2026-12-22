# SOP 03 — UI Delivery

**Layer:** 1 — Architecture
**Touchpoint:** `app.py` (Streamlit), navigation in `orchestrator.py`
**Purpose:** Provide a single-screen chat-style UI to request a test plan by Jira ID, show progress/errors, and deliver the rendered plan.

---

## Screen Layout

1. **Header** — product name, one-line description, connection status indicators.
2. **Sidebar — Settings**
   - Jira URL, Jira email, Jira API token (masked input).
   - Groq API key (masked input), Groq model.
   - Save settings → `config.json` (git-ignored).
   - Test Jira / Test Groq buttons with inline success/error messages.
   - Status summary (configured / missing).
3. **Main — Chat**
   - Conversation history rendered top to bottom.
   - Each assistant response shows:
     - Ticket summary strip (key, summary, type, priority, status).
     - Provider caption (`Groq · <model>`).
     - Rendered Markdown plan.
     - Download buttons: Markdown and JSON.
   - Empty state explains how to ask (example: `create a test plan for KAN-3`).
4. **Request Form**
   - Input: natural-language request (label visible; placeholder shows example only).
   - `Test cases` number input: 1–20, default 8.
   - `Create plan` submit button.
   - Request mentions like "5 test cases" override the numeric control.

## Data Flow

1. User submits request text.
2. UI starts spinner: "Fetching Jira ticket and drafting test plan".
3. Calls `orchestrator.run(request_text, test_case_count=...)`.
4. Orchestrator returns:
   - Success: ticket, plan, markdown, provider, model, artifact paths.
   - Failure: error envelope `{code, message, stage, retryable}`.
5. UI appends user and assistant entries to `st.session_state.chat_history` and rerenders.
6. On error, assistant entry stores error message and stage; no partial plan is shown as if successful.

## Config Precedence

1. `config.json` in the project folder (written by Settings form).
2. Project `.env` (seeded values).
3. Missing required values are reported via a banner and error messages; never invent defaults for credentials.

## UI States

| State | Expected behavior |
|---|---|
| Empty | Helpful prompt + example; no fake plan content |
| Loading | Spinner naming actual work; form locked for that run |
| Success | Ticket strip + plan + downloads |
| Error (config) | Banner naming missing fields and pointing to Settings |
| Error (Jira) | Actionable message with status/code |
| Error (LLM) | Actionable message; if JSON retry failed, clearly labeled invalid-output error |
| No Jira key | Assistant tells user how to format a Jira key request |

## Styling Rules (Product Register)

- Light warm-neutral canvas, deep ink text, single restrained teal accent.
- System sans-serif stack; clear hierarchy with larger headings and muted metadata.
- No gradients, glass effects, or decorative pill overload.
- Buttons use one action verb per label; sentence case.
- Visible form labels (placeholder is example only).
- Errors describe the failure and next step.
- Consistent spacing scale and readable measure for generated Markdown.
- Theme tokens live in `.streamlit/config.toml`; reusable CSS tokens and component styles live in `assets/styles.css`, injected by `app.py`.

## Accessibility and Responsiveness

- Form controls use visible labels.
- Color status is always paired with text (Configured / Missing).
- Tables in rendered Markdown remain readable on narrow columns; download options available for full artifacts.
- No fixed-height text containers that hide overflow.

## Verification

- `streamlit run app.py` renders without exceptions.
- Settings save persists to `config.json`.
- Test Jira / Test Groq buttons reflect actual results.
- Empty request is ignored; request without Jira key shows guidance.
- Valid request fetches ticket, calls Groq, renders plan and enables downloads.
