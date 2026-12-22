import sys
from pathlib import Path

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import jira_client
import llm_client
from config_store import CONFIG_PATH, load_config, save_config

st.set_page_config(page_title="Settings — Jira Test Case Generator", layout="wide")
st.title("Settings")
st.caption("Initial values come from `.env`; saved settings are written to `config.json`. Both files are ignored by git.")

config = load_config()

with st.form("settings_form"):
    st.subheader("Jira")
    jira_url = st.text_input("Jira URL", value=config["jira_url"], placeholder="https://your-site.atlassian.net")
    jira_email = st.text_input("Jira email", value=config["jira_email"], placeholder="you@example.com")
    jira_api_token = st.text_input("Jira API token", value=config["jira_api_token"], type="password")

    st.subheader("LLM")
    provider_options = ["ollama", "groq"]
    provider_index = provider_options.index(config["llm_provider"]) if config["llm_provider"] in provider_options else 0
    llm_provider = st.selectbox(
        "LLM provider",
        provider_options,
        index=provider_index,
        format_func=lambda value: "Ollama (local)" if value == "ollama" else "Groq (cloud)",
    )

    st.markdown("**Ollama (local)**")
    ollama_url = st.text_input("Ollama URL", value=config["ollama_url"])
    ollama_model = st.text_input("Ollama model", value=config["ollama_model"])

    st.markdown("**Groq (cloud fallback)**")
    groq_api_key = st.text_input("Groq API key", value=config["groq_api_key"], type="password")
    groq_model = st.text_input("Groq model", value=config["groq_model"])

    submitted = st.form_submit_button("Save settings")

if submitted:
    config = save_config(
        {
            "jira_url": jira_url,
            "jira_email": jira_email,
            "jira_api_token": jira_api_token,
            "llm_provider": llm_provider,
            "ollama_url": ollama_url,
            "ollama_model": ollama_model,
            "groq_api_key": groq_api_key,
            "groq_model": groq_model,
        }
    )
    st.success(f"Settings saved to {CONFIG_PATH}.")

st.subheader("Test connections")
current = {
    "jira_url": jira_url,
    "jira_email": jira_email,
    "jira_api_token": jira_api_token,
    "llm_provider": llm_provider,
    "ollama_url": ollama_url,
    "ollama_model": ollama_model,
    "groq_api_key": groq_api_key,
    "groq_model": groq_model,
}

jira_col, ollama_col, groq_col = st.columns(3)
with jira_col:
    if st.button("Test Jira connection", use_container_width=True):
        ok, message = jira_client.test_connection(current)
        st.success(message) if ok else st.error(message)
with ollama_col:
    if st.button("Test Ollama", use_container_width=True):
        ok, message = llm_client.test_ollama(current)
        st.success(message) if ok else st.error(message)
with groq_col:
    if st.button("Test Groq", use_container_width=True):
        ok, message = llm_client.test_groq(current)
        st.success(message) if ok else st.error(message)
