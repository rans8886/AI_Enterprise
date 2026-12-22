import base64
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config_store import load_config
from tools.errors import ToolError

STAGE = "fetch_ticket"
JIRA_KEY_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
FIELD_CACHE = {}


def _base_url(raw_url):
    raw = (raw_url or "").strip().rstrip("/")
    if not raw:
        raise ToolError("CONFIG_MISSING", "Jira URL is not configured. Add it in Settings or .env.", stage=STAGE)
    if "/browse/" in raw:
        raw = raw.split("/browse/", 1)[0].rstrip("/")
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    parsed = urlparse(raw)
    if not parsed.netloc:
        raise ToolError("CONFIG_MISSING", f"Jira URL is invalid: {raw_url}", stage=STAGE)
    return raw


def _headers(config):
    email = (config.get("jira_email") or "").strip()
    token = (config.get("jira_api_token") or "").strip()
    if not email or not token:
        raise ToolError(
            "CONFIG_MISSING",
            "Jira email and API token must be configured in Settings or .env.",
            stage=STAGE,
        )
    credentials = base64.b64encode(f"{email}:{token}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {credentials}", "Accept": "application/json"}


def _request(method, url, config, timeout=30, **kwargs):
    try:
        response = requests.request(method, url, headers=_headers(config), timeout=timeout, **kwargs)
    except requests.RequestException as exc:
        raise ToolError(
            "JIRA_UNAVAILABLE",
            f"Could not reach Jira at {url}: {exc}",
            retryable=True,
            stage=STAGE,
        ) from exc
    if response.status_code == 401:
        raise ToolError("JIRA_AUTH_FAILED", "Jira authentication failed (401). Check your email and API token.", stage=STAGE)
    if response.status_code == 403:
        raise ToolError("JIRA_FORBIDDEN", "Jira access denied (403). Your account does not have permission for this request.", stage=STAGE)
    if response.status_code == 404:
        raise ToolError("JIRA_NOT_FOUND", "Jira resource not found (404). Check the ticket key and Jira URL.", stage=STAGE)
    if response.status_code == 410:
        raise ToolError("JIRA_ENDPOINT_GONE", "This Jira API endpoint has been removed (410).", stage=STAGE)
    if response.status_code >= 400:
        raise ToolError(
            "JIRA_UNAVAILABLE",
            f"Jira API error ({response.status_code}): {response.text[:300]}",
            retryable=response.status_code >= 500,
            stage=STAGE,
        )
    try:
        return response.json()
    except ValueError as exc:
        raise ToolError("JIRA_UNAVAILABLE", "Jira returned an unexpected response.", stage=STAGE) from exc


def _adf_to_text(node):
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "\n".join(part for part in (_adf_to_text(item) for item in node) if part)
    if not isinstance(node, dict):
        return str(node)
    node_type = node.get("type")
    content = node.get("content")
    if node_type == "text":
        return node.get("text", "")
    if node_type == "hardBreak":
        return "\n"
    if node_type in {"paragraph", "heading", "listItem", "codeBlock", "blockquote", "panel", "bulletList", "orderedList"}:
        return _adf_to_text(content) + "\n"
    return _adf_to_text(content)


def _field_to_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (dict, list)):
        return _adf_to_text(value).strip()
    return str(value).strip()


def _extract_acceptance_criteria(description, custom_value):
    custom_text = _field_to_text(custom_value)
    if custom_text:
        return custom_text
    lines = (description or "").splitlines()
    captured = []
    capturing = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if capturing:
                captured.append("")
            continue
        if stripped.lower().rstrip(":") == "acceptance criteria":
            capturing = True
            continue
        heading = None
        heading_match = re.match(r"^#{1,6}\s*(.+?)\s*$", stripped) or re.match(r"^h[1-6]\.\s*(.+?)\s*$", stripped, re.IGNORECASE)
        bold_match = re.match(r"^\*{2}(.+?)\*{2}:?\s*$", stripped)
        if heading_match:
            heading = heading_match.group(1)
        elif bold_match:
            heading = bold_match.group(1)
        elif ":" in stripped and len(stripped) < 100:
            before, after = stripped.split(":", 1)
            if "acceptance criteria" in before.lower():
                if after.strip():
                    captured.append(after.strip())
                capturing = True
                continue
            if capturing and re.fullmatch(r"[A-Za-z][A-Za-z0-9 /&_-]{0,60}", before.strip()):
                break
        if heading is not None:
            if "acceptance criteria" in heading.lower():
                capturing = True
                continue
            if capturing:
                break
        if capturing:
            captured.append(stripped)
    return "\n".join(captured).strip()


def _acceptance_field_id(base_url, config):
    if base_url in FIELD_CACHE:
        return FIELD_CACHE[base_url]
    field_id = None
    try:
        fields = _request("GET", f"{base_url}/rest/api/2/field", config)
    except ToolError:
        fields = []
    if isinstance(fields, list):
        for field in fields:
            name = str(field.get("name", "")).lower()
            if "acceptance criteria" in name:
                field_id = field.get("id")
                break
        if not field_id:
            for field in fields:
                name = str(field.get("name", "")).lower()
                if "acceptance" in name:
                    field_id = field.get("id")
                    break
    FIELD_CACHE[base_url] = field_id
    return field_id


def _person_name(value):
    if not isinstance(value, dict):
        return "Not specified"
    return value.get("displayName") or value.get("emailAddress") or "Not specified"


def _text_or_default(value):
    text = _field_to_text(value)
    return text if text else "Not specified"


def fetch_ticket(ticket_key, config=None):
    key = (ticket_key or "").strip().upper()
    if not JIRA_KEY_RE.match(key):
        raise ToolError(
            "INVALID_JIRA_KEY",
            f"'{ticket_key}' is not a valid Jira key. Expected a key like KAN-3.",
            stage=STAGE,
        )
    config = config or load_config()
    base_url = _base_url(config.get("jira_url"))
    ac_field_id = _acceptance_field_id(base_url, config)
    fields = ["summary", "description", "status", "priority", "issuetype", "labels", "components", "reporter", "assignee"]
    if ac_field_id:
        fields.append(ac_field_id)
    data = _request("GET", f"{base_url}/rest/api/2/issue/{key}", config, params={"fields": ",".join(fields)})
    issue_fields = data.get("fields") or {}
    description = _field_to_text(issue_fields.get("description"))
    custom_ac = issue_fields.get(ac_field_id) if ac_field_id else None
    acceptance_criteria = _extract_acceptance_criteria(description, custom_ac)
    issue_key = data.get("key") or key
    status = issue_fields.get("status") or {}
    priority = issue_fields.get("priority") or {}
    issue_type = issue_fields.get("issuetype") or {}
    components = issue_fields.get("components") or []
    labels = [str(label) for label in (issue_fields.get("labels") or []) if str(label).strip()]
    return {
        "key": issue_key,
        "url": f"{base_url}/browse/{issue_key}",
        "summary": issue_fields.get("summary") or "Not specified",
        "description": description or "Not specified",
        "acceptance_criteria": acceptance_criteria or "Not specified",
        "issue_type": issue_type.get("name") or "Not specified",
        "priority": priority.get("name") or "Not specified",
        "status": status.get("name") or "Not specified",
        "labels": labels,
        "components": [str(item.get("name")) for item in components if item.get("name")],
        "reporter": _person_name(issue_fields.get("reporter")),
        "assignee": _person_name(issue_fields.get("assignee")),
        "source": {
            "provider": "jira",
            "fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        },
    }


def test_connection(config=None):
    config = config or load_config()
    try:
        base_url = _base_url(config.get("jira_url"))
        data = _request("GET", f"{base_url}/rest/api/2/myself", config)
        name = data.get("displayName") or data.get("emailAddress") or "Jira user"
        return True, f"Connected to Jira as {name}."
    except ToolError as exc:
        return False, exc.message


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python tools/fetch_ticket.py <JIRA-KEY>")
        sys.exit(1)
    try:
        ticket_data = fetch_ticket(sys.argv[1])
        print(json.dumps(ticket_data, indent=2, ensure_ascii=False))
    except ToolError as error:
        print(json.dumps({"error": {"code": error.code, "message": error.message}}, indent=2, ensure_ascii=False))
        sys.exit(1)
