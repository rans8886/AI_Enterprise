# SOP 01 — Fetch Jira Ticket

**Layer:** 1 — Architecture
**Tool:** `tools/fetch_ticket.py`
**Purpose:** Deterministically fetch one Jira ticket by key and normalize it into the `TicketContext` schema.

---

## Inputs

| Input | Type | Source | Rules |
|---|---|---|---|
| `ticket_key` | string | Parsed from UI request | Uppercase; pattern `^[A-Z][A-Z0-9]+-\d+$` |
| `jira_url` | string | Config (`.env` or `config.json`) | Required; supports site URL or `/browse/...` URL |
| `jira_email` | string | Config | Required |
| `jira_api_token` | string | Config | Required; never logged or returned |

## Step-by-Step Logic

1. Validate configuration completeness. Missing fields → `CONFIG_MISSING` error envelope.
2. Normalize the Jira key (trim, uppercase) and validate against the Jira key pattern.
3. Normalize the base URL:
   - Trim whitespace and trailing `/`.
   - If `/browse/` is present, keep only the prefix before it.
   - If no scheme, prefix `https://`.
   - Require a non-empty host.
4. Build Basic auth header from `email:api_token`.
5. Discover a dedicated acceptance-criteria custom field (cached per base URL):
   - `GET {base}/rest/api/2/field`.
   - Prefer field name containing `acceptance criteria`; fallback to any name containing `acceptance`.
   - If the field endpoint fails, continue without a custom field.
6. Fetch the ticket:
   - `GET {base}/rest/api/2/issue/{key}?fields=summary,description,status,priority,issuetype,labels,components,reporter,assignee[,customfield]`.
7. Normalize description:
   - String → trim text (wiki markup retained).
   - Dict/list (ADF) → recursively extract `text` nodes with newlines for paragraphs/headings/lists.
8. Extract acceptance criteria in priority order:
   1. Dedicated custom field value when present and non-empty.
   2. Description section headed `Acceptance Criteria` (plain, `#` heading, `hN.`, bold, or `Label:` style). Capture until the next heading/label section.
   3. Otherwise `"Not specified"`.
9. Apply defaults: every missing text field becomes `"Not specified"`; `labels`/`components` default to `[]`; reporter/assignee default to `"Not specified"`.
10. Return `TicketContext` with `source.provider = "jira"` and ISO-8601 `source.fetched_at`.

## Output Schema — `TicketContext`

```json
{
  "key": "KAN-3",
  "url": "https://<site>.atlassian.net/browse/KAN-3",
  "summary": "...",
  "description": "...",
  "acceptance_criteria": "...",
  "issue_type": "...",
  "priority": "...",
  "status": "...",
  "labels": [],
  "components": [],
  "reporter": "...",
  "assignee": "...",
  "source": {"provider": "jira", "fetched_at": "2026-12-22T17:00:00+05:30"}
}
```

## Error Mapping

| Condition | Code | Retryable |
|---|---|---|
| Missing config field | `CONFIG_MISSING` | No |
| Malformed/invalid key | `INVALID_JIRA_KEY` | No |
| HTTP 401 | `JIRA_AUTH_FAILED` | No |
| HTTP 403 | `JIRA_FORBIDDEN` | No |
| HTTP 404 | `JIRA_NOT_FOUND` | No |
| HTTP 410 | `JIRA_ENDPOINT_GONE` | No |
| Connection error / timeout | `JIRA_UNAVAILABLE` | Yes |
| Other HTTP 4xx/5xx | `JIRA_UNAVAILABLE` | 5xx yes, 4xx no |

## Edge Cases

- User pastes full browse URL or lowercase key → normalized before request.
- Ticket has empty description → `"Not specified"`.
- Ticket description is ADF JSON → converted to plain text.
- No acceptance-criteria field on instance (verified on current Jira) → fallback parser runs.
- Current Jira Cloud instance rejects legacy search (`/rest/api/2/search` → 410); this tool never calls search.
- Response missing optional nested objects (status/priority/issuetype) → default to `"Not specified"`.
- Request timeout: 30 seconds.

## Verification

```bash
python -c "from tools.fetch_ticket import fetch_ticket; print(fetch_ticket('KAN-3'))"
```

Live check must return a normalized dict with a populated `key` and `summary`.
