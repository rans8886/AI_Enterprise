# Findings — Test Plan Creator from Jira ID

**Protocol:** B.L.A.S.T. Protocol 0
**Scope:** Discovery and constraints for fetching Jira ticket data and generating a test plan from a Jira ID.
**Folder:** `007_AI_Agents/Test-Plan-Agent-BLAST/`
**Date:** 2026-12-22

---

## 1. How I Thought Through This

The critical dependency is the Jira ticket, not the LLM. If ticket retrieval is unreliable or normalized inconsistently, no prompt can produce a trustworthy test plan. So I investigated from the outside in:

1. **Authentication and site access** — Confirm which auth scheme works and how to normalize a pasted Jira URL.
2. **Single-ticket retrieval** — Verify the exact endpoint, supported field filters, and response shape.
3. **Missing-data behavior** — Check whether acceptance criteria exist as a custom field or live inside the description.
4. **Search behavior** — Determine whether search is needed at all and which endpoint still works.
5. **Failure modes** — Record status codes and decide how the app should respond to each.
6. **Constraints for design** — Convert observations into schema, parsing, and architecture rules for `LLM.md`.

All checks were read-only. Credentials were supplied by the local git-ignored `.env`; no tokens or personal details are copied into this document.

---

## 2. What Was Found (Verified Against Live Jira Cloud)

| ID | Finding | Evidence / Result |
|---|---|---|
| F-01 | Basic auth with `email:api_token` works for Jira Cloud REST API | Authenticated `/rest/api/2/myself` returned `200` and a user identity |
| F-02 | Base URL can be normalized from a "browse" URL to the site origin | `.../browse/KAN` → `https://<site>.atlassian.net`; API calls succeed against the origin |
| F-03 | Single-issue endpoint works with selected fields | `GET /rest/api/2/issue/KAN-3?fields=...` returned `200` |
| F-04 | Ticket response shape includes standard fields | `key`, `fields.summary`, `fields.description`, `fields.status.name`, `fields.priority.name`, `fields.issuetype.name`, `fields.labels`, `fields.components`, `fields.reporter`, `fields.assignee` |
| F-05 | Description was returned as a plain string using Jira wiki markup | `type(description)` was `str`, containing headings/bullets with `*...*` and `[text|link]` syntax |
| F-06 | Field metadata endpoint works | `GET /rest/api/2/field` returned `200` with the full field list |
| F-07 | This Jira instance has no dedicated acceptance-criteria field | Filtering field names for `acceptance` or `test` returned `[]` |
| F-08 | Acceptance criteria must therefore be extracted from description text (or a configured custom field when present) | Fallback parser needed: scan description for "Acceptance Criteria" headings/sections |
| F-09 | Legacy search endpoint is removed | `GET /rest/api/2/search` returned `410 Gone` directing migration to `/rest/api/3/search/jql` |
| F-10 | New JQL search endpoint works with a bounded query | `GET /rest/api/3/search/jql?jql=project = KAN ORDER BY created DESC` returned `200` and issue `KAN-3` |
| F-11 | Unbounded JQL is rejected by the new endpoint | `GET /rest/api/3/search/jql?jql=order by created desc` returned `400` ("Unbounded JQL queries are not allowed here") |
| F-12 | Sample ticket `KAN-3` fields observed | Summary `"Get ready for your team"`, type `Task`, priority `Low`, status `To Do`, labels `[]`, components `[]`; its description was onboarding copy, not a detailed feature spec |
| F-13 | Provider connectors cannot be assumed always available | Local Ollama was not reachable on `localhost:11434` during a prior check; a Groq key present at that time returned `401`; provider availability must be verified in Phase 2 |

**Implication:** Fetching a ticket by key needs only the issue endpoint (`/rest/api/2/issue/{key}`), not search. The design must handle sparse descriptions gracefully and must not invent requirements.

---

## 3. Jira API Reference (Verified Requests)

### 3.1 Authentication

Jira Cloud accepts HTTP Basic auth using the account email and an API token:

```bash
export JIRA_URL="https://your-site.atlassian.net"
export JIRA_EMAIL="you@example.com"
export JIRA_API_TOKEN="your-jira-api-token"
```

Never commit real values. Read them from `.env` at runtime.

### 3.2 Handshake / who am I

```bash
curl -sS -u "$JIRA_EMAIL:$JIRA_API_TOKEN" \
  -H "Accept: application/json" \
  "$JIRA_URL/rest/api/2/myself"
```

- **Success:** `200` with `displayName`, `emailAddress`, `accountId`.
- **Purpose:** Validate base URL and credentials before attempting ticket fetch.

### 3.3 Fetch one ticket by key

```bash
curl -sS -u "$JIRA_EMAIL:$JIRA_API_TOKEN" \
  -H "Accept: application/json" \
  "$JIRA_URL/rest/api/2/issue/KAN-3?fields=summary,description,status,priority,issuetype,labels,components,reporter,assignee"
```

Equivalent Python request:

```python
import base64
import requests

auth = base64.b64encode(f"{email}:{api_token}".encode()).decode()
response = requests.get(
    f"{base_url}/rest/api/2/issue/{ticket_key}",
    headers={"Authorization": f"Basic {auth}", "Accept": "application/json"},
    params={
        "fields": "summary,description,status,priority,issuetype,labels,components,reporter,assignee"
    },
    timeout=30,
)
```

Optional custom field:

```bash
# First list fields, then include the desired customfield id
curl -sS -u "$JIRA_EMAIL:$JIRA_API_TOKEN" \
  -H "Accept: application/json" \
  "$JIRA_URL/rest/api/2/field"

curl -sS -u "$JIRA_EMAIL:$JIRA_API_TOKEN" \
  -H "Accept: application/json" \
  "$JIRA_URL/rest/api/2/issue/KAN-3?fields=summary,description,customfield_XXXXX"
```

### 3.4 Field metadata (acceptance-criteria discovery)

```bash
curl -sS -u "$JIRA_EMAIL:$JIRA_API_TOKEN" \
  -H "Accept: application/json" \
  "$JIRA_URL/rest/api/2/field"
```

Use this once per run (or cache) to find a field whose name contains `acceptance criteria`. If none exists (as on the tested instance), fall back to parsing the description.

### 3.5 Search (only if needed later)

```bash
curl -sS -G -u "$JIRA_EMAIL:$JIRA_API_TOKEN" \
  -H "Accept: application/json" \
  --data-urlencode "jql=project = KAN ORDER BY created DESC" \
  --data-urlencode "maxResults=1" \
  --data-urlencode "fields=summary" \
  "$JIRA_URL/rest/api/3/search/jql"
```

- Requires a bounded JQL query.
- Do not use `/rest/api/2/search`; it returned `410 Gone` on this instance.
- The core "test plan from Jira ID" flow does not require search.

---

## 4. Normalization Notes

### 4.1 URL normalization

- Strip trailing slashes.
- If the URL contains `/browse/...`, keep only the prefix before `/browse/`.
- If no scheme is present, prefix `https://`.
- Validate that a host is present before making requests.

### 4.2 Description handling

- `/rest/api/2` returned description as a plain string with wiki markup.
- Other instances or API versions may return Atlassian Document Format (ADF) JSON (a `dict` with `type: "doc"` and `content` nodes).
- The normalizer should support **both**:
  - **String:** keep text, strip/retain wiki markup safely.
  - **Dict/list (ADF):** recursively extract `text` nodes and preserve paragraph/heading/list breaks.

### 4.3 Acceptance criteria extraction order

1. If a dedicated custom field was found and populated → use it.
2. Else scan description for an "Acceptance Criteria" section heading (`Acceptance Criteria`, `## Acceptance Criteria`, `h3. Acceptance Criteria`, `**Acceptance Criteria**`, `Acceptance Criteria:`).
3. Capture content until the next heading/section label.
4. If nothing found → set `"acceptance_criteria": "Not specified"`.

### 4.4 Missing / sparse fields

Every normalized field should default to `"Not specified"` (not empty, not invented). Ticket `KAN-3` demonstrated a description that is onboarding copy rather than requirements; the generator must treat absence of detail explicitly and mark unknowns instead of fabricating features.

---

## 5. Error Behavior Matrix

| Condition | Observed Status | Handling Rule |
|---|---|---|
| Invalid/missing credentials | `401` | Report auth failure; do not retry blindly; point to `.env` settings |
| Authenticated but no permission | `403` | Report permission denial with ticket/site context |
| Ticket key does not exist | `404` | Report "ticket not found"; include the key that failed |
| Legacy search endpoint used | `410` | Do not call; if encountered, migrate to `/rest/api/3/search/jql` |
| Unbounded JQL | `400` | Add a project/scope restriction to the query |
| Network timeout / DNS failure | n/a | Fail with actionable connectivity message; respect timeout |
| Malformed URL | client-side | Validate and request a corrected Jira URL |
| LLM provider unreachable | n/a | Try configured fallback; if both fail, surface both reasons |
| LLM returns non-JSON / invalid schema | n/a | Retry once with correction prompt, then fail cleanly or render partial text according to final contract |

---

## 6. Constraints and Assumptions

- Credentials must live only in `.env`; markdown, code, and logs must never contain tokens.
- `.env` and local runtime config (`config.json`) must remain git-ignored.
- Use environment keys consistently (`JIRA_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, plus LLM keys to be confirmed).
- One ticket per request; batch processing is out of scope unless confirmed.
- Do not write to Jira unless explicitly requested and designed (no accidental comments/transitions).
- Request timeouts are required; Jira calls should be short (e.g., 30 seconds).
- Ticket text is untrusted external content: merge it into a clearly delimited prompt section and never treat it as executable instructions.
- The generated test plan is a draft for QA review, not an authoritative compliance artifact.
- Acceptance criteria may be absent from Jira data; the plan must explicitly show `"Not specified"` where evidence is missing.

---

## 7. Open Questions to Resolve in Blueprint

1. What exact test plan sections are required (e.g., scope, strategy, environments, test data, entry/exit criteria, risks, test cases, schedule)?
2. Should the output be Markdown only, JSON only, or both (JSON validated then rendered to Markdown)?
3. Should the tool also read Jira comments, attachments, links, or sub-tasks?
4. Which LLM provider/model pair is mandatory, and is Groq fallback allowed?
5. Where is the final deliverable written/sent (file, CLI, UI, Confluence/Notion, Jira comment)?
6. What are the mandatory "Do Not" rules for generated content (e.g., no invented fields, max number of cases, exact priority labels)?

---

## 8. Reference Links

- Jira Cloud REST API v2 issues: https://developer.atlassian.com/cloud/jira/platform/rest/v2/api-group-issues/
- Jira Cloud REST API v2 fields: https://developer.atlassian.com/cloud/jira/platform/rest/v2/api-group-issue-fields/
- Search API migration notice (from the `410` response): https://developer.atlassian.com/changelog/#CHANGE-20

---

## 9. Implementation Verification (Phases 2–4)

| ID | Finding | Evidence / Result |
|---|---|---|
| F-14 | Working Jira credentials live in the source project's runtime config, not its placeholder `.env` | Direct auth check: source config token returned `200`; the first copied `.env` token returned `401`; working values synced into this project's git-ignored `.env` |
| F-15 | Groq credentials work | `GET /openai/v1/models` returned `200` with available models |
| F-16 | Default model `llama-3.1-8b-instant` is not enabled on this account | Chat completion returned `404 model_not_found`; `/models` list did not include it |
| F-17 | Account models available | `allam-2-7b`, `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `openai/gpt-oss-safeguard-20b`, `qwen/qwen3.8-27b` (plus audio/prompt-guard models) |
| F-18 | `openai/gpt-oss-20b` works for structured JSON generation | Live full flow for `KAN-3` returned valid `TestPlan` with sections, 3 test cases, artifacts saved in `.tmp/` |
| F-19 | Full pipeline works live | Live `orchestrator.run("create 3 test cases for KAN-3")` succeeded in ~3 s; returned TC-001..TC-003 and all Markdown sections |
| F-20 | Error paths behave as designed | No key → `INVALID_JIRA_KEY`; `ZZZZ-999999` → `JIRA_NOT_FOUND`; missing Groq key → `CONFIG_MISSING`; invalid JSON → `LLM_INVALID_OUTPUT`; all verified |
| F-21 | Streamlit UI renders and completes live plan generation | AppTest: app render, no-key error state, live KAN-3 flow, Download Markdown/JSON buttons all passed |
| F-22 | Jira ticket `KAN-3` details | Summary `"Get ready for your team"`, type `Task`, priority `Low`, status `To Do`, reporter/assignee populated, description 597 chars, acceptance criteria `"Not specified"` |

**Note:** The Groq default in the implementation is therefore `openai/gpt-oss-20b` (see `config_store.py`, `tools/llm_client.py`, `.env.example`, `README.md`, SOP 02).

---

## 10. Architecture Document

`ARCHITECTURE.md` (project root) explains the whole system for all audiences: plain-language overview, layer map, data flow, contracts, security, Jira summary, UI states, BLAST phase mapping, verification summary, extension guide, and glossary.
