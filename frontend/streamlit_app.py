
import os
import sys
from pathlib import Path
from uuid import uuid4

import requests
import streamlit as st
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

st.set_page_config(
    page_title="Insurance AI",
    page_icon=":material/shield:",
    layout="wide",
)


st.session_state.setdefault("messages", [])
st.session_state.setdefault("token", "")
st.session_state.setdefault("thread_id", str(uuid4()))
st.session_state.setdefault("pending_question", None)
st.session_state.setdefault("logged_in_user", None)


def api_base_url() -> str:
    base_url = (
        os.getenv("BASEURL")
        or os.getenv("BASE_URL_API")
        or "http://127.0.0.1:8001"
    )
    return base_url.rstrip("/")


def clear_conversation() -> None:
    st.session_state.messages = []
    st.session_state.thread_id = str(uuid4())


with st.sidebar:
    st.title("Insurance AI")
    st.caption("Customer assistant")

    if not st.session_state.token:
        st.markdown("### Sign in")
        with st.form("login_form", clear_on_submit=False):
            username = st.text_input(
                "Email",
                placeholder="customer@insurance.com",
                key="login_username",
            )
            password = st.text_input(
                "Password",
                type="password",
                key="login_password",
            )
            submitted = st.form_submit_button("Sign in", width="stretch")

        if submitted:
            if not username.strip() or not password:
                st.error("Username and password are required.")
            else:
                try:
                    response = requests.post(
                        f"{api_base_url()}/login",
                        data={"username": username.strip(), "password": password},
                        timeout=10,
                    )
                    try:
                        login_result = response.json()
                    except requests.JSONDecodeError:
                        login_result = {}

                    if not response.ok:
                        detail = login_result.get("detail")
                        raise RuntimeError(
                            detail
                            if isinstance(detail, str)
                            else f"Login failed with HTTP {response.status_code}."
                        )
                    if not login_result.get("access_token"):
                        raise RuntimeError(
                            "Login response did not include an access token."
                        )
                    st.session_state.token = login_result["access_token"]
                    st.session_state.logged_in_user = {
                        "user_id": login_result.get("user_id"),
                        "role": login_result.get("role"),
                        "email": username.strip(),
                    }
                    st.success("Signed in successfully.")
                    st.rerun()
                except requests.RequestException as error:
                    st.error(f"Login failed: {error}")
                except (RuntimeError, ValueError) as error:
                    st.error(str(error))
    else:
        user = st.session_state.logged_in_user or {}
        st.success(
            f"Signed in"
            + (f" as {user.get('email')}" if user.get("email") else "")
        )
        if st.button("Sign out", width="stretch"):
            st.session_state.token = ""
            st.session_state.logged_in_user = None
            clear_conversation()
            st.rerun()

    st.divider()
    st.markdown("### Quick questions")

    if st.button("Check my claim status", width="stretch"):
        st.session_state.pending_question = "What is my latest claim status?"

    if st.button("Show my policy details", width="stretch"):
        st.session_state.pending_question = "Show my insurance policy details."

    if st.button("Explain claim rejection", width="stretch"):
        st.session_state.pending_question = (
            "Explain why an insurance claim can be rejected."
        )

    st.divider()
    if st.button("Clear conversation", width="stretch"):
        clear_conversation()
        st.rerun()


st.title("Insurance AI assistant")
st.caption(
    "Ask about insurance policies, claims, and customer support."
)

if (st.session_state.logged_in_user or {}).get("role") == "Admin":
    st.subheader("Claims overview")
    try:
        response = requests.get(
            f"{api_base_url()}/claims",
            headers={"Authorization": f"Bearer {st.session_state.token}"},
            timeout=10,
        )
        response.raise_for_status()
        claims = response.json()
        if claims:
            st.dataframe(claims, hide_index=True, width="stretch")
        else:
            st.info("There are no claims to display.")
    except requests.RequestException as error:
        st.error(f"Could not load claims: {error}")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

question = st.chat_input(
    "Ask something about your insurance...",
    submit_mode="disable",
)

if st.session_state.pending_question:
    question = st.session_state.pending_question
    st.session_state.pending_question = None

if question:
    if not st.session_state.token:
        st.error("Please sign in before asking a question.")
    else:
        st.session_state.messages.append({"role": "user", "content": question})

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Insurance agent is processing..."):
                try:
                    from backend.agents.customer_agent import agent_customer_details

                    answer = agent_customer_details(
                        user_input=question,
                        current_access_token=st.session_state.token,
                        thread_id=st.session_state.thread_id,
                    )
                    st.markdown(answer)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )
                except Exception as error:
                    error_message = f"Agent execution failed: {error}"
                    st.error(error_message)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": error_message}
                    )
