
import streamlit as st
from uuid import uuid4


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

    token = st.text_input(
        "Enter JWT Access Token",
        type="password"
    )

    if st.button("Set Token"):

        if token.strip():
            st.session_state.token = token.strip()
            st.success("Token configured")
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

                    from backend.agents.customer_agent import agent_customer_details

                    answer = agent_customer_details(
                        user_input=question,
                        current_access_token=st.session_state.token,
                        thread_id=st.session_state.thread_id
                    )

                    st.markdown(answer)

                    # Store actual agent response
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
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
