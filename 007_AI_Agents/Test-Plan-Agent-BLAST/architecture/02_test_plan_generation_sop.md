# SOP 02 — Generate Test Plan

**Layer:** 1 — Architecture
**Tools:** `tools/build_prompt.py`, `tools/llm_client.py`, `tools/render_plan.py`
**Purpose:** Turn a normalized `TicketContext` into a validated `TestPlan` JSON object and rendered Markdown.

---

## Inputs

| Input | Type | Source | Rules |
|---|---|---|---|
| `ticket` | `TicketContext` | `tools/fetch_ticket.py` | Required |
| `test_case_count` | integer | UI control or parsed request | Range 1–20; default 8 |
| `prompt_template` | string | `templates/test_plan_template.md` | Must contain required placeholders |
| `groq_api_key` | string | Config | Required; never logged |
| `groq_model` | string | Config | Default `openai/gpt-oss-20b` (verified available; `llama-3.1-8b-instant` returned `model_not_found` on this account) |

## Prompt Assembly (`tools/build_prompt.py`)

1. Load `templates/test_plan_template.md`.
2. Serialize `TicketContext` as formatted JSON and wrap it in `<ticket_context>` delimiters.
3. Substitute placeholders deterministically:
   - `{{TICKET_KEY}}` → normalized key
   - `{{TICKET_CONTEXT}}` → JSON ticket context
   - `{{TEST_CASE_COUNT}}` → integer as string
4. Raise `TEMPLATE_MISSING` if the template file cannot be read or any placeholder remains.

## LLM Call (`tools/llm_client.py`)

1. Provider is **Groq** (confirmed by user; no local Ollama fallback in v1).
2. Endpoint: `POST https://api.groq.com/openai/v1/chat/completions`.
3. Headers: `Authorization: Bearer <GROQ_API_KEY>`, JSON content type.
4. Payload:
   ```json
   {
     "model": "<groq_model>",
     "messages": [{"role": "user", "content": "<assembled prompt>"}],
     "temperature": 0.2,
     "max_tokens": 4096
   }
   ```
5. Timeout: 90 seconds. Retry once on HTTP 429/5xx with a short delay.
6. Map failures:
   - 401 → `LLM_AUTH_FAILED`
   - 429 → `LLM_RATE_LIMITED` (retryable)
   - 400 → `LLM_BAD_REQUEST`
   - 5xx / connection / timeout → `LLM_UNAVAILABLE` (retry once automatically)
   - Missing key/model → `CONFIG_MISSING`
   - Note: if a model is configured but not enabled for the account, Groq returns 404/`model_not_found`; the client maps it to `LLM_UNAVAILABLE` with the provider message.
7. Return the assistant message text only.

## Parsing and Validation (`tools/render_plan.py`)

1. Strip optional Markdown code fences (` ```json ... ``` `).
2. Extract the outermost JSON object and `json.loads` it.
3. If parsing fails, orchestrator retries the LLM once with a correction suffix. Second failure → `LLM_INVALID_OUTPUT`.
4. Validate/normalize against `TestPlan`:
   - Ensure `ticket_key`, `title`, `overview` are strings; default `"Not specified"`.
   - Ensure object sections `scope` (`in_scope`, `out_of_scope`), `test_strategy` (`approach`, `test_types`, `levels`), `risks` (objects with `risk`, `mitigation`), `schedule` (objects with `milestone`, `owner`, `target_date`).
   - Ensure arrays: `environments` (objects `name`, `details`), `test_data`, `entry_criteria`, `exit_criteria`, `assumptions`.
   - When a required section is empty or missing, use a single item `"Not specified"`.
   - `test_cases`: array of objects; normalize `priority` to `High | Medium | Low` (unknown → `Medium`); `steps` to non-empty string array; assign sequential IDs `TC-001`, `TC-002`, ...
   - Cap test cases at `test_case_count` if the LLM returns more.
5. Inject deterministic metadata:
   ```json
   {"provider": "groq", "model": "<groq_model>", "fallback_used": false}
   ```

## Rendering Contract

`plan_to_markdown(plan)` outputs sections in fixed order:

1. Title + overview
2. Scope (In scope / Out of scope)
3. Test Strategy (approach, types, levels)
4. Test Environments
5. Test Data
6. Entry Criteria
7. Exit Criteria
8. Risks and Mitigations (table)
9. Test Cases (table: `ID | Title | Preconditions | Steps | Expected Result | Priority`)
10. Schedule (table)
11. Assumptions
12. Metadata line (provider, model)

Markdown cells escape `|` and turn newlines into `<br>` so tables remain valid.

## Precision Rules from the Prompt Template

- Output ONLY one valid JSON object; no preamble, no closing notes, no code fences.
- Use only provided ticket data; missing info → `"Not specified"`.
- Do not invent fields, features, environments, dates, or scope.
- Priority limited to `High`, `Medium`, `Low`.
- Test IDs sequential: `TC-001`, `TC-002`, ...
- Steps formatted as numbered strings (`1. ...`).
- Each test case is distinct; no duplicates.

## Artifacts

After successful generation, write to `.tmp/`:
- `.tmp/<KEY>_<timestamp>_plan.json` — validated `TestPlan`
- `.tmp/<KEY>_<timestamp>_plan.md` — rendered Markdown
- `.tmp/<KEY>_<timestamp>_prompt.txt` — assembled prompt (no secrets)
- `.tmp/<KEY>_<timestamp>_ticket.json` — normalized ticket

## Verification

- Unit: malformed JSON, code-fenced JSON, missing sections, > requested test cases.
- Live: one Groq call for a real ticket must produce parseable JSON and all Markdown sections.
- Error: missing Groq key, invalid key, provider down.
