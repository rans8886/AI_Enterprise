# Task Plan — Test Plan Creator from Jira ID

> **B.L.A.S.T. Protocol 0 — Initialization → Phases 1–4 implemented**
> User approved executing Phases 1–4 in one go on 2026-12-22. Phase 5 (automation triggers) remains optional and not started.

## 1. Status Snapshot

| Item | Value |
|---|---|
| Protocol | 0–4 complete; Phase 5 optional |
| Working folder | `007_AI_Agents/Test-Plan-Agent-BLAST/` |
| Objective | Create a test plan creator from a Jira ID |
| Current gate | Phases 1–4 delivered; awaiting user review |
| Code in `tools/` | Implemented (`fetch_ticket.py`, `build_prompt.py`, `llm_client.py`, `render_plan.py`, `errors.py`) |
| LLM provider | Groq — `openai/gpt-oss-20b` (verified available; default model) |
| UI | Streamlit chat UI (`app.py`) + sidebar settings |
| Architecture overview | `ARCHITECTURE.md` |
| Credential source | `.env` (git-ignored; working credentials synced from source project) + `config.json` runtime settings |
| Status docs | `findings.md`, `progress.md`, `LLM.md`, `architecture/*.md` updated |

> **Scope note:** The referenced `chapter_07_AI_Agents` folder does not exist in this workspace. The matching chapter folder is `007_AI_Agents/`, and all work stayed inside `007_AI_Agents/Test-Plan-Agent-BLAST/`.

---

## 2. North Star (Confirmed)

Given a Jira ticket ID (for example `KAN-3`), produce a structured, reviewable **test plan** consistently and reliably by:

1. Deterministically fetching the ticket from Jira REST API.
2. Normalizing ticket data into the `TicketContext` schema.
3. Merging ticket context into the test plan prompt template.
4. Generating the plan with Groq (`openai/gpt-oss-20b`).
5. Validating the JSON against the `TestPlan` contract and rendering Markdown.
6. Delivering it in a Streamlit chat UI with Markdown/JSON downloads and `.tmp/` artifacts.

**Confirmed non-goals:** multi-user auth, production SaaS deployment, batch processing, Jira write-back, database infrastructure.

---

## 3. Goals — Status

### Business / functional goals
- [x] Accept a natural-language request and extract the Jira key (`[A-Za-z][A-Za-z0-9]+-\d+`, normalized uppercase).
- [x] Fetch summary, description, acceptance criteria, issue type, priority, status, labels, components, reporter, and assignee.
- [x] Generate a structured test plan covering Overview, Scope, Test Strategy, Environments, Test Data, Entry/Exit Criteria, Risks, Test Cases, Schedule, Assumptions.
- [x] Render the plan as readable Markdown and download Markdown + JSON.
- [x] Show provider/model metadata in the UI and validation metadata.

### Engineering goals
- [x] Deterministic fetch, prompt assembly, validation, and rendering; LLM only generates plan text.
- [x] Credentials centralized in `.env` / `config.json`; never hardcoded or logged.
- [x] Three layers: SOPs (`architecture/`), orchestration (`orchestrator.py`), tools (`tools/`).
- [x] Atomic tools independently testable (`fetch_ticket.py` CLI, module tests).
- [x] Clear errors for auth, permission, not found, removed endpoint, provider outages, invalid JSON.

### Quality goals
- [x] Strict JSON schema validation and normalization before rendering.
- [x] Missing data becomes `"Not specified"`; no fabricated ticket details.
- [x] Live verification against real Jira (`KAN-3`) and Groq, with outcomes recorded in `progress.md`.

---

## 4. Resolved Blueprint Decisions (Phase 1)

| Question | Decision |
|---|---|
| North Star | Chat request with Jira ID → fetch ticket → structured test plan (test cases embedded) → Markdown/JSON |
| Integrations | Jira Cloud REST API (`/rest/api/2/issue/{key}`) + Groq API; credentials taken from existing workspace `.env`/config |
| Source of Truth | Jira ticket fields; acceptance criteria custom field → description section → `"Not specified"` |
| Delivery Payload | Streamlit UI in `app.py`; Markdown in chat; Markdown/JSON downloads; `.tmp/` artifacts |
| Behavioral Rules | JSON-only output, `Not specified` for missing data, priorities `High/Medium/Low`, sequential `TC-###`, numbered steps, 1–20 test cases (default 8) |
| Provider / model | Groq `openai/gpt-oss-20b` (verified available; `llama-3.1-8b-instant` returned `model_not_found`) |

---

## 5. Phase Checklist

### Phase 0 — Protocol 0 Initialization — COMPLETE
- [x] Read `BLAST.md` and `Prompt_Used.md`.
- [x] Confirm protocol 0 requirements: project memory files + `LLM.md` constitution + execution halt.
- [x] Confirm work stays inside `007_AI_Agents/Test-Plan-Agent-BLAST/`.
- [x] Run read-only Jira discovery checks (auth, field listing, issue fetch, JQL search).
- [x] Create `task_plan.md`, `findings.md`, `progress.md`, `LLM.md`.
- [x] Confirm no secrets or API keys are written into markdown files.

### Phase 1 — B: Blueprint — COMPLETE
- [x] Discovery questions resolved by user instruction (all phases in one go; Groq LLM from other folder; UI to request/fetch).
- [x] Data schemas confirmed in `LLM.md` (`TicketContext`, `TestPlan`, error envelope).
- [x] Research verified live Jira endpoints/response shapes (`findings.md`).
- [x] Approval: user instructed execution of phases 1–4; implementation delivered.

### Phase 2 — L: Link — COMPLETE
- [x] `.env.example` created; `.env` copied/synced from working source; git-ignore rules verified.
- [x] `tools/fetch_ticket.py` handshake: `/rest/api/2/myself` → 200; issue fetch `KAN-3` → 200.
- [x] `tools/llm_client.py` handshake: Groq models endpoint → 200; `/models` listed; model selected and verified.
- [x] Error mapping verified: 401/403/404/410/timeout paths implemented.
- [x] Handshake results recorded in `progress.md`.

### Phase 3 — A: Architect (3-Layer Build) — COMPLETE
- [x] Layer 1 SOPs: `architecture/01_jira_fetch_sop.md`, `02_test_plan_generation_sop.md`, `03_ui_delivery_sop.md` (written before code).
- [x] Layer 2 navigation: `orchestrator.py` (parse key → validate config → fetch → prompt → Groq → parse/validate → render → save `.tmp/`).
- [x] Layer 3 tools:
  - [x] `tools/errors.py`
  - [x] `tools/fetch_ticket.py`
  - [x] `tools/build_prompt.py`
  - [x] `tools/llm_client.py`
  - [x] `tools/render_plan.py`
- [x] Templates: `templates/test_plan_template.md`
- [x] Config layer: `config_store.py` (`.env` + `config.json`).
- [x] Whole-system architecture document: `ARCHITECTURE.md`.

### Phase 4 — S: Stylize — COMPLETE
- [x] Streamlit UI (`app.py`): chat history, empty state, ticket strip, provider caption, plan render, downloads, error panels.
- [x] Sidebar settings: Jira URL/email/token, Groq key/model, Save + Test Jira/Test Groq.
- [x] Theme tokens: `.streamlit/config.toml` + CSS custom properties; warm neutral + teal accent.
- [x] Responsive/accessible defaults: visible labels, text+color status, no fixed-height text containers.
- [x] Verification: AppTest render, no-key error flow, live KAN-3 flow with download buttons.
- [ ] Final output reviewed and accepted by the user.

### Phase 5 — Trigger (Optional) — NOT STARTED
- [ ] Confirm whether scheduled runs, webhook triggers, or CI hooks are wanted.
- [ ] If yes, define idempotency, logging, and failure escalation.

---

## 6. Definition of Done

- [x] Blocking Discovery Questions resolved and recorded.
- [x] Data schema confirmed and documented in `LLM.md`.
- [x] Blueprint approved via user instruction to build Phases 1–4.
- [x] Jira and Groq handshakes pass and are logged.
- [x] Each tool in `tools/` is deterministic, testable, and verified.
- [x] End-to-end run converts a real Jira ID into a complete, schema-valid test plan.
- [x] Edge cases verified: missing Jira key, invalid key (404), missing Groq key, invalid JSON, provider/model availability.
- [x] No credentials appear in source, docs, logs, or committed files.
- [ ] Final output reviewed and accepted by the user.

---

## 7. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Jira ticket descriptions are sparse or onboarding text | Weak or generic plan | `"Not specified"` for missing data; no fabrication; plan grounded in ticket fields |
| Acceptance criteria stored in description or custom fields | Missed requirements | Field metadata lookup + description section fallback |
| Jira API changes (legacy search returned 410) | Broken integration | Use only verified issue endpoint; map 410 explicitly |
| LLM output not valid JSON / drifts from schema | Rendering/Automation failures | Strict JSON contract; correction retry once; normalization layer; deterministic renderer |
| Configured Groq model unavailable on account | Generation fails | Startup model check via `/models`; default switched to verified `openai/gpt-oss-20b` |
| Secrets leaked into repo or logs | Credential exposure | `.gitignore` for `.env`, `config.json`, `.tmp/`, `.venv/`; no secrets in docs/artifacts; masked password inputs |
| Scope creep (execution, Jira writeback, dashboards) | Delays core deliverable | Non-goals frozen; defer extras to Phase 5/backlog |

---

## 8. Quick Checklist View

- [x] Protocol 0 documents created
- [x] Discovery decisions recorded
- [x] Schema confirmed
- [x] Blueprint approved
- [x] Jira + Groq handshakes verified
- [x] SOPs written before tools
- [x] 3-layer implementation complete
- [x] Stylized output implemented and verified
- [x] Architecture documentation added (`ARCHITECTURE.md`)
- [x] Definition of Done satisfied (except user acceptance)
- [ ] User reviews final output and accepts
