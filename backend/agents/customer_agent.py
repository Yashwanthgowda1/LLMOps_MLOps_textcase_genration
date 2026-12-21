import os
import sys
from pathlib import Path

from typing import Optional
from pydantic import BaseModel, Field

from deepagents import create_deep_agent
from langchain_groq import ChatGroq
from deepagents.backends import StateBackend
from langgraph.checkpoint.memory import InMemorySaver
from langchain_openai import ChatOpenAI

if __package__:
    from ..tools import registry
    
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from backend.tools import registry


# 1. Model configuration
# GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# if not GROQ_API_KEY:
#     raise RuntimeError("Groq_API_KEY environment variable is missing")


# MODEL = "openai/gpt-oss-120b"

# llm = ChatGroq(
#     model=MODEL,
#     api_key=GROQ_API_KEY,
#     temperature=0,
#     max_tokens=2000,
#     reasoning_format="parsed",
#     timeout=None,
#     max_retries=2,
# )

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if not OPENROUTER_API_KEY:
    raise RuntimeError("OPENROUTER_API_KEY environment variable is missing")

MODEL = "openai/gpt-oss-120b"

llm = ChatOpenAI(
    model=MODEL,
    api_key=OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1",
    temperature=0,
    max_tokens=2000,
    timeout=None,
    max_retries=2,
)


# 2. Pydantic output schema
class InsuranceResponse(BaseModel):
    answer: str = Field(description="Human-readable response")
    status: str = Field(description="Insurance or claim or realted status")
    next_action: Optional[str] = None
    tool_call: str = Field(description="Insurance or claim or related tools called")


# NEW: Separate structured LLM for formatting the final response.
# This call happens after the tool-enabled agent has finished. with strcured llm grq function
# structured_llm = llm.with_structured_output(InsuranceResponse, method="json_mode")


# 3. Collect insurance tools
insurance_tools = registry.get_insurance_tools()


# 4. Configure backend and checkpointer
backend = StateBackend()
checkpointer = InMemorySaver()


# 5. Configure researcher
subagents = [
    {
        "name": "researcher",
        "description": "Researches insurance information and returns summaries.",
        "system_prompt": (
            "You are an insurance research specialist. "
            "The customer authenticates through the Streamlit UI. Never ask for "
            "their access token, username, or password. "
            "Use customer and policy API tools for account-specific facts. Use "
            "search_company_guidance for policy coverage, exclusions, company "
            "guidelines, or general claim rejection reasons. Never infer that a "
            "customer's claim was rejected or why; state a recorded decision "
            "only when an API result explicitly provides it. Never invent facts."
        ),
        "tools": insurance_tools,
        "model": llm,
    }
]


approval_tool_names = [
    "create_customer",
    "update_customer",
    "delete_customer",
    "create_claim",
    "update_claim",
    "delete_claim",
    "create_claim_document",
    "update_claim_document",
    "delete_claim_document",
    "create_claim_assessment",
    "update_claim_assessment",
    "delete_claim_assessment",
    "create_claim_settlement",
    "update_claim_settlement",
    "delete_claim_settlement",
    "create_document",
    "update_document",
    "delete_document",
    "create_health_member",
    "update_health_member",
    "delete_health_member",
    "create_insurance_product",
    "update_insurance_product",
    "delete_insurance_product",
    "create_vehicle",
    "update_vehicle",
    "delete_vehicle",
    "create_premium",
    "update_premium",
    "delete_premium",
    "create_payment",
    "update_payment",
    "delete_payment",
    "create_payment_receipt",
    "update_payment_receipt",
    "delete_payment_receipt",
    "create_policy",
    "update_policy",
    "delete_policy",
    "create_policy_coverage",
    "update_policy_coverage",
    "delete_policy_coverage",
    "create_risk_profile",
    "update_risk_profile",
    "delete_risk_profile",
    "create_underwriting_decision",
    "update_underwriting_decision",
    "delete_underwriting_decision",
]

registered_tool_names = {tool.name for tool in insurance_tools}
interrupt_on = {
    tool_name: True
    for tool_name in approval_tool_names
    if tool_name in registered_tool_names
}


# 6. Create agent only once
agent = create_deep_agent(
    model=llm,
    tools=insurance_tools,
    system_prompt=(
        "You are an insurance assistant. The customer authenticates through the "
        "Streamlit UI. Never ask for, repeat, or reveal their access token, "
        "username, or password. Use the available authenticated tools for "
        "account-specific requests. Use search_company_guidance for policy "
        "coverage, exclusions, company guidelines, and general claim rejection "
        "reasons. Use customer/claim API tools for customer-specific records and "
        "status. Do not describe a general rejection reason as the reason for a "
        "customer's claim: report a rejection only if an API result confirms it, "
        "and give a reason only if that result provides one. If it does not, say "
        "the specific decision or reason is not available in the records. For "
        "questions unrelated to insurance, policies, claims, or company support, "
        "politely explain that you can only help with those topics and do not "
        "call tools. Never invent facts or make coverage guarantees."
    ),
    backend=backend,
    subagents=subagents,
    interrupt_on=interrupt_on,
    checkpointer=checkpointer,
)


# 7. Function called by Streamlit
def agent_customer_details(
    user_input: str, current_access_token: str, thread_id: str | None = None
) -> str:

    if not current_access_token or not current_access_token.strip():
        raise ValueError(
            "Authentication is required. Set the access token in the Streamlit sidebar."
        )

    if not user_input.strip():
        return "Please enter a question."

    # Same thread continues across messages
    config = {
        "configurable": {
            "thread_id": thread_id,
            "customer_token": current_access_token.strip(),
        }
    }

    # 2step Invoke agent
    result = agent.invoke(
        {"messages": [
            
            {
            "role": "user",
             
            "content": user_input
            
            }
            
            ]
         },
        config=config
        
    )
    # NEW: Check whether the agent paused for human approval.
    # Do not format an interrupted execution as a final answer.
    if result.get("__interrupt__"):
        return "This action requires human approval before it can continue."

    # NEW: Extract the agent's final response as plain text.
    agent_answer = result["messages"][-1].content


    
    if not isinstance(agent_answer, str):
            agent_answer = str(agent_answer)
    # NEW: Convert the agent's response into the Pydantic schema.
    response = InsuranceResponse(
        answer=agent_answer,
        status="Not provided",
        next_action=None,
        tool_call="NOT Called",
    )

    # response = structured_llm.invoke(
    # f"""
    # Convert the following insurance agent response into a structured JSON object.

    # Return ONLY valid JSON with exactly these four keys:

    # {{
    #     "answer": "A human-readable response for the user",
    #     "status": "The insurance policy or claim status. Use 'Not provided' if unavailable.",
    #     "next_action": "The next recommended action, or null if no action is required.",
    #     "tool_call": "The name of the tool called by the agent. Use 'NOT Called' if no tool was called."
    # }}

    # Rules:
    # 1. Do not invent or assume missing information.
    # 2. Keep the answer clear and user-friendly.
    # 3. Extract the actual insurance or claim status from the agent response.
    # 4. Mention the actual tool name used to answer the user's question.
    # 5. If multiple tools were called, mention all their names.
    # 6. If no tool was called or tool information is unavailable, use "NOT Called".

    # Agent response:
    # {agent_answer}
    # """
    # )

    # Extract structured response
    answer = response.answer

    if response.status:
        answer += f"\n\nStatus: {response.status}"

    if response.next_action:
        answer += f"\n\nNext action: {response.next_action}"

    return answer
