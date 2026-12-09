from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from unittest.mock import Mock
from uuid import uuid4
# it is oython inbuild created own object things using simplenamespace
from types import SimpleNamespace
import pytest

from langgraph.checkpoint.memory import InMemorySaver

# create the facing the realtime llm and chekc what responce is that jwt tocken get storing if i make fake and thraeds

@pytest.fixture(autouse=True)
def setup_environment(monkeypatch):
    print("\nSetting up test environment...")
    monkeypatch.setenv("OPENROUTER_API_KEY", "Testing-key-face")
    yield
    print("exiting from model cleans")
    

@pytest.fixture
def test_context():
    return {
        "token": "fake-token-123",
        "thread_id": str(uuid4())
    }
    
    
@pytest.fixture
def customer_agent():
    from backend.agents import customer_agent
    return customer_agent    

# creating memeory to validate at one place
@pytest.fixture
def saver():
    return InMemorySaver()


@pytest.fixture
def fake_llm(monkeypatch, customer_agent):
     """Replace the real agent and structured_llm with fakes."""
     
    #  this agnet esponce valiadtion
     invoke = Mock(
        
        return_value={
        "messages": 
        [
            
            SimpleNamespace(
            content="Agent response from fake data")
            
            ]
        
        })
    #  how insternal build my agent responce in baseline model types anser
     structured_invoke_output = Mock(
        return_value=SimpleNamespace(
        answer="This answer is from mock testing",
        status="Active",
        next_action=None,
        tool_call="NOT Called"
    )
)
     monkeypatch.setattr(customer_agent, "agent", SimpleNamespace(invoke=invoke))
     monkeypatch.setattr(customer_agent, "structured_llm", SimpleNamespace(invoke=structured_invoke_output))
     return SimpleNamespace(invoke=invoke, structured_invoke=structured_invoke_output)
 
 
# ex dummy data
# from unittest.mock import Mock

# fake = Mock()

# fake.invoke(
#     "Hello",
#     config={"thread_id": "123"}
# )

# print(fake.invoke.call_args)
# print(fake.invoke.call_args.args)
# print(fake.invoke.call_args.kwargs)
# print(fake.invoke.call_args.kwargs["config"]) 

# pytest test cases
def test_token_and_thread_id_passed_to_config(customer_agent, fake_llm):
    answer, checkpointer, thread_id = customer_agent.agent_customer_details(
        user_input="Check my claim",
        current_access_token=" runtime-test-token ",
        thread_id="runtime-test-thread",
    )
    assert thread_id == "runtime-test-thread"
    assert checkpointer is customer_agent.checkpointer
    assert answer == "This answer is from mock testing\n\nStatus: Active"
    assert fake_llm.invoke.call_args.kwargs["config"]["configurable"] == {
        "thread_id": "runtime-test-thread",
        "customer_token": "runtime-test-token",
    }
    fake_llm.structured_invoke.assert_called_once()
    structured_response = fake_llm.structured_invoke.return_value
    assert structured_response.status == "Active"
    assert structured_response.next_action is None
    assert structured_response.tool_call == "NOT Called"
    assert "\n\nNext action:" not in answer


def test_empty_access_token_is_rejected_before_agent_call(customer_agent, fake_llm):
    with pytest.raises(ValueError, match="Authentication is required"):
        customer_agent.agent_customer_details(
            user_input="Check my claim",
            current_access_token=" ",
            thread_id="runtime-test-thread",
        )

    fake_llm.invoke.assert_not_called()
    fake_llm.structured_invoke.assert_not_called()
    

def test_check_secrates_inside_memory_orinput(customer_agent, test_context, fake_llm):
    token = test_context["token"]
    thread_id = test_context["thread_id"]
    customer_agent.agent_customer_details(
                user_input="Check my claim",
                current_access_token=token,
                thread_id=thread_id,
            )
    # chekc the tocken is went to input -> llm
    agent_input = fake_llm.invoke.call_args.args[0]
    messages = agent_input["messages"]
    for message in messages:
        assert token not in str(message)
        
    # output it is exposed  and this another way acccess the output eighter return_value or indexx
    out_put_values = fake_llm.structured_invoke.call_args.args[0]
    assert token not in out_put_values
   
    
    # inmeorycheckopetiner it went duplicate data 

    assert  fake_llm.invoke.call_args.kwargs["config"]["configurable"] == {
                    "thread_id": thread_id,
                    "customer_token": token,
                }
    
    
        