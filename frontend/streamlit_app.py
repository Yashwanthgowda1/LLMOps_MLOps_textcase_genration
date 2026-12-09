
import sys
from pathlib import Path
from uuid import uuid4

import requests
import streamlit as st

project_root = Path(__file__).resolve().parents[1]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backend.tools.http_client import api_request
from backend.agents.customer_agent import agent_customer_details

# ---------------- SESSION STATE ----------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "token" not in st.session_state:
    st.session_state.token = ""

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid4())

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.title("🛡️ Insurance AI")
    st.markdown("### Customer Authentication")

    token_username_username = st.text_input(
        "Email",
        type="email",
        placeholder="customer@insurance.com"
    )
    token_username_password = st.text_input(
            "password",
            type="password"
        )

    if st.button("Sign in"):
        try:
            response = api_request(
                method="POST",
                path="/login",
                data={
                    "username": token_username_username,
                    "password": token_username_password,
                },
            )
        except requests.HTTPError as error:
            detail = "Invalid email or password"
            if error.response is not None:
                try:
                    detail = error.response.json().get("detail", detail)
                except requests.JSONDecodeError:
                    pass
            st.error(detail)
        except requests.RequestException:
            st.error("Cannot reach the backend API at http://localhost:8000")
        else:
            actual_tocken_genarted = response.json().get("access_token", "")

            if isinstance(actual_tocken_genarted, str) and actual_tocken_genarted.strip():
                st.session_state.token = actual_tocken_genarted.strip()
                st.success("Login successful")
            else:
                st.error("Authentication token is required")

    st.divider()

    st.markdown("### Quick Questions")

    if st.button("Check my claim status"):
        st.session_state.pending_question = (
            "What is my latest claim status?"
        )

    if st.button("Show my policy details"):
        st.session_state.pending_question = (
            "Show my insurance policy details."
        )

    if st.button("Explain claim rejection"):
        st.session_state.pending_question = (
            "Explain why an insurance claim can be rejected."
        )

    st.divider()

    if st.button("Clear Conversation"):
        st.session_state.messages = []
        st.session_state.thread_id = str(uuid4())
        st.rerun()


# ---------------- MAIN UI ----------------

st.title("🛡️ Insurance AI Assistant")

st.caption(
    "Your intelligent assistant for insurance policies, "
    "claims and customer support."
)

st.divider()


# ---------------- CHAT HISTORY ----------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ---------------- USER INPUT ----------------

question = st.chat_input(
    "Ask something about your insurance..."
)


# Handle sidebar quick questions
if st.session_state.pending_question:

    question = st.session_state.pending_question
    st.session_state.pending_question = None


# ---------------- AGENT EXECUTION ----------------

if question:

    # Check token
    if not st.session_state.token:

        st.error("Authentication required. Please set your JWT token.")

    else:

        # Store user message
        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        # Call backend agent
        with st.chat_message("assistant"):

            with st.spinner("Insurance agent is processing..."):

                try:


                    answer, checkpointer, thread_id = agent_customer_details(
                        user_input=question,
                        current_access_token=st.session_state.token,
                        thread_id=st.session_state.thread_id
                    )

                    st.markdown(answer)

                    # Store actual agent response
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "thred_id": thread_id
                    })

                except Exception as error:

                    error_message = (
                        f"Agent execution failed: {str(error)}"
                    )

                    st.error(error_message)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_message
                    })
