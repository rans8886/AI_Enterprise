import re
from pathlib import Path

import streamlit as st

import jira_client
import llm_client
from config_store import load_config, missing_jira_fields

TICKET_KEY_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9]+-\d+)\b")
TEST_COUNT_RE = re.compile(r"\b(\d+)\s+(?:test\s*cases?|testcases?|tcs?)\b", re.IGNORECASE)
DEFAULT_TEST_COUNT = 10


def _load_template():
    base = Path(__file__).resolve().parent
    candidates = (
        base / "templates" / "testcase_creator.md",
        base.parent / "templates" / "testcase_creator.md",
    )
    for path in candidates:
        if path.is_file():
            return path.read_text(encoding="utf-8")
    raise FileNotFoundError("Test case template not found. Expected templates/testcase_creator.md.")


def _parse_test_count(message):
    match = TEST_COUNT_RE.search(message)
    if match:
        count = int(match.group(1))
        if 1 <= count <= 50:
            return count
    return DEFAULT_TEST_COUNT


def _build_prompt(template, ticket, count):
    requirements = "\n".join(
        [
            f"Jira Ticket: {ticket['key']}",
            f"Summary: {ticket['summary']}",
            f"Issue Type: {ticket['issue_type']}",
            f"Priority: {ticket['priority']}",
            f"Status: {ticket['status']}",
            f"Labels: {ticket['labels']}",
            f"Components: {ticket['components']}",
            f"Reporter: {ticket['reporter']}",
            f"Assignee: {ticket['assignee']}",
            "",
            "Description:",
            ticket["description"],
            "",
            "Acceptance Criteria:",
            ticket["acceptance_criteria"],
        ]
    )
    prompt = template.replace("[NUMBER]", str(count))
    return prompt.replace("[PASTE REQUIREMENTS HERE]", requirements)


def _provider_label(result, config, ticket):
    if result["provider"] == "ollama":
        model = config.get("ollama_model") or llm_client.DEFAULT_OLLAMA_MODEL
        return f"Generated via Ollama ({model}) for {ticket['key']} — {ticket['summary']}"
    model = config.get("groq_model") or llm_client.DEFAULT_GROQ_MODEL
    if result.get("fallback"):
        return f"Generated via Groq ({model}) for {ticket['key']} — Ollama unavailable, fallback used"
    return f"Generated via Groq ({model}) for {ticket['key']} — {ticket['summary']}"


def _handle_message(message):
    match = TICKET_KEY_RE.search(message)
    if not match:
        return {
            "role": "assistant",
            "content": "I could not find a Jira ticket key in your message. Try something like: `create test cases for JIRA-102`.",
        }

    ticket_key = match.group(1).upper()
    config = load_config()
    missing = missing_jira_fields(config)
    if missing:
        return {
            "role": "assistant",
            "content": f"I need Jira credentials before I can fetch {ticket_key}. Missing: {', '.join(missing)}. Open **Settings** in the sidebar and save them.",
        }

    try:
        ticket = jira_client.fetch_ticket(ticket_key, config)
    except jira_client.JiraError as exc:
        return {"role": "assistant", "content": f"**Failed to fetch {ticket_key} from Jira.**\n\n{exc}"}

    try:
        template = _load_template()
    except (OSError, FileNotFoundError) as exc:
        return {"role": "assistant", "content": f"**Could not load the test case template.**\n\n{exc}"}

    prompt = _build_prompt(template, ticket, _parse_test_count(message))
    try:
        result = llm_client.generate(prompt, config)
    except llm_client.LLMError as exc:
        return {"role": "assistant", "content": f"**Test case generation failed.**\n\n{exc}"}

    return {
        "role": "assistant",
        "content": result["text"],
        "provider_label": _provider_label(result, config, ticket),
    }


st.set_page_config(page_title="Jira Test Case Generator", layout="wide")
st.title("Jira Test Case Generator")
st.caption("Ask for test cases for a Jira ticket. Configure Jira and LLM credentials on the Settings page.")

config = load_config()
missing = missing_jira_fields(config)
if missing:
    st.warning(f"Jira credentials are not fully configured (missing: {', '.join(missing)}). Open **Settings** in the sidebar to add them.")

with st.sidebar:
    st.header("Status")
    st.write("Jira:", "Configured" if not missing else "Not configured")
    provider = config.get("llm_provider")
    if provider == "groq":
        st.write("LLM:", f"Groq ({config.get('groq_model')})")
    else:
        fallback = "with Groq fallback" if config.get("groq_api_key") else "no Groq fallback configured"
        st.write("LLM:", f"Ollama ({config.get('ollama_model')}) — {fallback}")
    if missing:
        st.caption("Use the Settings page to save credentials.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant" and message.get("provider_label"):
            st.caption(message["provider_label"])
        st.markdown(message["content"])

with st.form("chat_form", clear_on_submit=True):
    input_col, button_col = st.columns([5, 1])
    with input_col:
        user_input = st.text_input(
            "Message",
            placeholder="create test cases for JIRA-102",
            label_visibility="collapsed",
        )
    with button_col:
        submitted = st.form_submit_button("Send", use_container_width=True)

if submitted and user_input.strip():
    user_message = user_input.strip()
    st.session_state.messages.append({"role": "user", "content": user_message})
    with st.chat_message("user"):
        st.markdown(user_message)
    with st.chat_message("assistant"):
        with st.spinner("Fetching Jira ticket and generating test cases..."):
            assistant_message = _handle_message(user_message)
        if assistant_message.get("provider_label"):
            st.caption(assistant_message["provider_label"])
        st.markdown(assistant_message["content"])
    st.session_state.messages.append(assistant_message)
