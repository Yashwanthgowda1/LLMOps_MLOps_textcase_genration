from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

from ..http_client import api_request, api_request_json


@tool
def list_health_members(
    config: RunnableConfig,
    policy_id: int | None = None,
) -> list[dict[str, Any]]:
    """List covered health members for policies visible to the user."""
    return api_request_json(
        "GET",
        "/health-members",
        config=config,
        params={"policy_id": policy_id},
    )


@tool
def get_health_member(member_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Get one covered health member."""
    return api_request_json(
        "GET",
        f"/health-members/{member_id}",
        config=config,
    )


@tool
def create_health_member(
    member_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Add a covered health member to an accessible policy."""
    return api_request_json(
        "POST",
        "/health-members",
        config=config,
        json=member_data,
    )


@tool
def update_health_member(
    member_id: int,
    member_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update a covered health member."""
    return api_request_json(
        "PATCH",
        f"/health-members/{member_id}",
        config=config,
        json=member_data,
    )


@tool
def delete_health_member(member_id: int, config: RunnableConfig) -> str:
    """Delete a covered health member."""
    api_request(
        "DELETE",
        f"/health-members/{member_id}",
        config=config,
    )
    return f"Health member {member_id} deleted."
