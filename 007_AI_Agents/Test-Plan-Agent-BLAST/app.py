import json
from html import escape
from pathlib import Path

import streamlit as st

import config_store
import orchestrator
from tools import fetch_ticket as jira_tool
from tools import llm_client as llm_tool

STYLE_PATH = Path(__file__).resolve().parent / "assets" / "styles.css"

st.set_page_config(page_title="Jira Test Plan Creator", layout="wide")
st.markdown(f"<style>{STYLE_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

config = config_store.load_config()
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


def _badge(label, ok):
    cls = "tp-badge tp-badge-ok" if ok else "tp-badge tp-badge-warn"
    state = "Configured" if ok else "Missing"
    return f'<span class="{cls}"><span class="tp-dot"></span>{escape(label)}: {state}</span>'


def _render_ticket_strip(ticket):
    key = escape(str(ticket.get("key", "")))
    url = escape(str(ticket.get("url", "")))
    summary = escape(str(ticket.get("summary", "")))
    issue_type = escape(str(ticket.get("issue_type", "")))
    priority = escape(str(ticket.get("priority", "")))
    status = escape(str(ticket.get("status", "")))
    st.markdown(
        f'<div class="tp-ticket">'
        f'<div class="tp-ticket-top">'
        f'<a class="tp-ticket-key" href="{url}" target="_blank" rel="noopener noreferrer">{key}</a>'
        f'<span class="tp-ticket-summary">{summary}</span>'
        f"</div>"
        f'<div class="tp-ticket-meta">{issue_type} · Priority {priority} · {status}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_assistant_message(entry, index):
    if entry.get("type") == "error":
        title = escape(str(entry.get("title", "Could not create the test plan.")))
        message = escape(str(entry.get("content", "")))
        meta = f"Code: {escape(str(entry.get('code', '')))} · Stage: {escape(str(entry.get('stage', '')))}"
        st.markdown(
            f'<div class="tp-error"><strong>{title}</strong>{message}'
            f'<div class="tp-meta" style="margin-top:0.4rem">{meta}</div></div>',
            unsafe_allow_html=True,
        )
        return
    ticket = entry.get("ticket")
    if ticket:
        _render_ticket_strip(ticket)
    st.caption(f"Groq · {entry.get('model', '')}")
    st.markdown(entry.get("markdown", ""))
    if ticket and entry.get("plan"):
        download_col_md, download_col_json = st.columns(2)
        with download_col_md:
            st.download_button(
                "Download Markdown",
                data=entry["markdown"],
                file_name=f"{ticket['key']}_test_plan.md",
                mime="text/markdown",
                key=f"download_md_{index}",
                width="stretch",
            )
        with download_col_json:
            st.download_button(
                "Download JSON",
                data=json.dumps(entry["plan"], indent=2, ensure_ascii=False),
                file_name=f"{ticket['key']}_test_plan.json",
                mime="application/json",
                key=f"download_json_{index}",
                width="stretch",
            )


with st.sidebar:
    st.markdown('<div class="tp-side-title">Connection settings</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="tp-side-note">Saved to config.json on this machine. Initial values come from .env.</div>',
        unsafe_allow_html=True,
    )
    with st.form("settings_form"):
        jira_url = st.text_input("Jira URL", value=config["jira_url"], placeholder="https://your-site.atlassian.net")
        jira_email = st.text_input("Jira email", value=config["jira_email"], placeholder="you@example.com")
        jira_api_token = st.text_input("Jira API token", value=config["jira_api_token"], type="password")
        groq_api_key = st.text_input("Groq API key", value=config["groq_api_key"], type="password")
        groq_model = st.text_input("Groq model", value=config["groq_model"])
        save_clicked = st.form_submit_button("Save settings", width="stretch")

    settings_values = {
        "jira_url": jira_url,
        "jira_email": jira_email,
        "jira_api_token": jira_api_token,
        "groq_api_key": groq_api_key,
        "groq_model": groq_model,
    }
    if save_clicked:
        config = config_store.save_config(settings_values)
        st.success("Settings saved.")

    test_jira_col, test_groq_col = st.columns(2)
    with test_jira_col:
        if st.button("Test Jira", width="stretch", key="test_jira"):
            ok, message = jira_tool.test_connection(settings_values)
            st.success(message) if ok else st.error(message)
    with test_groq_col:
        if st.button("Test Groq", width="stretch", key="test_groq"):
            ok, message = llm_tool.test_connection(settings_values)
            st.success(message) if ok else st.error(message)

    missing = config_store.missing_fields(config)
    if missing:
        st.warning(f"Missing: {', '.join(missing)}")
    st.caption(f"Config file: {config_store.CONFIG_PATH.name}")

jira_ok = config_store.is_jira_configured(config)
groq_ok = config_store.is_groq_configured(config)

st.markdown(
    f'<div class="tp-header">'
    f'<div><h1>Jira Test Plan Creator</h1>'
    f'<p class="tp-subtitle">Ask for a test plan by Jira ID. The app fetches the ticket from Jira and drafts a structured plan with Groq.</p></div>'
    f'<div class="tp-badges">{_badge("Jira", jira_ok)}{_badge("Groq", groq_ok)}</div>'
    f"</div>",
    unsafe_allow_html=True,
)

if missing:
    st.warning(f"Connection settings are incomplete: {', '.join(missing)}. Open the sidebar to add them.")

if not st.session_state.chat_history:
    st.markdown(
        '<div class="tp-empty">'
        "<h2>Create a test plan from any Jira ticket</h2>"
        "<p>Enter a request with a Jira key. The app fetches the ticket, reads its summary, description, and acceptance criteria, then drafts a structured test plan with Groq.</p>"
        '<span class="tp-example">create a test plan for KAN-3</span>'
        '<span class="tp-example">draft 5 test cases for KAN-3</span>'
        "</div>",
        unsafe_allow_html=True,
    )
else:
    for index, message in enumerate(st.session_state.chat_history):
        with st.chat_message(message["role"]):
            if message["role"] == "user":
                st.markdown(message["content"])
            else:
                _render_assistant_message(message, index)

with st.form("request_form", clear_on_submit=True):
    request_col, count_col, send_col = st.columns([5.5, 1.2, 1.3], vertical_alignment="bottom")
    with request_col:
        request_text = st.text_input("Request", placeholder="create a test plan for KAN-3")
    with count_col:
        test_case_count = st.number_input("Test cases", min_value=1, max_value=20, value=8, step=1)
    with send_col:
        submitted = st.form_submit_button("Create plan", type="primary", width="stretch")

if submitted:
    request_text = (request_text or "").strip()
    if not request_text:
        st.caption("Enter a request that includes a Jira key, for example: create a test plan for KAN-3.")
    else:
        st.session_state.chat_history.append({"role": "user", "content": request_text})
        with st.chat_message("user"):
            st.markdown(request_text)
        with st.chat_message("assistant"):
            with st.spinner("Fetching the Jira ticket and drafting the test plan."):
                result = orchestrator.run(request_text, config, default_test_case_count=int(test_case_count))
            if result.get("ok"):
                entry = {
                    "role": "assistant",
                    "ticket": result["ticket"],
                    "plan": result["plan"],
                    "markdown": result["markdown"],
                    "model": result["model"],
                }
            else:
                error = result.get("error", {})
                entry = {
                    "role": "assistant",
                    "type": "error",
                    "title": "Could not create the test plan.",
                    "content": error.get("message", "Unknown error."),
                    "code": error.get("code", ""),
                    "stage": error.get("stage", ""),
                }
            _render_assistant_message(entry, len(st.session_state.chat_history))
        st.session_state.chat_history.append(entry)
