from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

from ..http_client import api_request, api_request_json


@tool
def list_policies(config: RunnableConfig) -> list[dict[str, Any]]:
    """List policies visible to the authenticated user."""
    return api_request_json("GET", "/policies", config=config)


@tool
def get_policy(policy_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Get a policy the authenticated user is allowed to access."""
    return api_request_json(
        "GET",
        f"/policies/{policy_id}",
        config=config,
    )


@tool
def create_policy(
    policy_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create a policy using an Admin or assigned Agent token."""
    return api_request_json(
        "POST",
        "/policies",
        config=config,
        json=policy_data,
    )


@tool
def update_policy(
    policy_id: int,
    policy_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update a policy the authenticated staff member can access."""
    return api_request_json(
        "PATCH",
        f"/policies/{policy_id}",
        config=config,
        json=policy_data,
    )


@tool
def delete_policy(policy_id: int, config: RunnableConfig) -> str:
    """Delete a policy. Requires an Admin token."""
    api_request(
        "DELETE",
        f"/policies/{policy_id}",
        config=config,
    )
    return f"Policy {policy_id} deleted."


@tool
def list_policy_coverage(
    policy_id: int,
    config: RunnableConfig,
) -> list[dict[str, Any]]:
    """List coverage records for a policy."""
    return api_request_json(
        "GET",
        f"/policies/{policy_id}/coverage",
        config=config,
    )


@tool
def create_policy_coverage(
    policy_id: int,
    coverage_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Add coverage to a policy using an authorized staff token."""
    payload = dict(coverage_data)
    payload["policy_id"] = policy_id
    return api_request_json(
        "POST",
        f"/policies/{policy_id}/coverage",
        config=config,
        json=payload,
    )


@tool
def get_policy_coverage(
    coverage_id: int,
    config: RunnableConfig,
) -> dict[str, Any]:
    """Get a policy coverage record by ID."""
    return api_request_json(
        "GET",
        f"/policy-coverage/{coverage_id}",
        config=config,
    )


@tool
def update_policy_coverage(
    coverage_id: int,
    coverage_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update a policy coverage record."""
    return api_request_json(
        "PATCH",
        f"/policy-coverage/{coverage_id}",
        config=config,
        json=coverage_data,
    )


@tool
def delete_policy_coverage(coverage_id: int, config: RunnableConfig) -> str:
    """Delete a policy coverage record. Requires Admin or Underwriter access."""
    api_request(
        "DELETE",
        f"/policy-coverage/{coverage_id}",
        config=config,
    )
    return f"Policy coverage {coverage_id} deleted."
