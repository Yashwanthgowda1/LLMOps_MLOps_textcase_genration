from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

from ..http_client import api_request, api_request_json


@tool
def list_underwriting_decisions(
    config: RunnableConfig,
    policy_id: int | None = None,
) -> list[dict[str, Any]]:
    """List underwriting decisions. Requires an Admin or Underwriter token."""
    return api_request_json(
        "GET",
        "/underwriting-decisions",
        config=config,
        params={"policy_id": policy_id},
    )


@tool
def get_underwriting_decision(
    decision_id: int,
    config: RunnableConfig,
) -> dict[str, Any]:
    """Get an underwriting decision. Requires an Admin or Underwriter token."""
    return api_request_json(
        "GET",
        f"/underwriting-decisions/{decision_id}",
        config=config,
    )


@tool
def create_underwriting_decision(
    decision_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create an underwriting decision. Requires an Admin or Underwriter token."""
    return api_request_json(
        "POST",
        "/underwriting-decisions",
        config=config,
        json=decision_data,
    )


@tool
def update_underwriting_decision(
    decision_id: int,
    decision_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update an underwriting decision. Requires an Admin or Underwriter token."""
    return api_request_json(
        "PATCH",
        f"/underwriting-decisions/{decision_id}",
        config=config,
        json=decision_data,
    )


@tool
def delete_underwriting_decision(
    decision_id: int,
    config: RunnableConfig,
) -> str:
    """Delete an underwriting decision. Requires an Admin token."""
    api_request(
        "DELETE",
        f"/underwriting-decisions/{decision_id}",
        config=config,
    )
    return f"Underwriting decision {decision_id} deleted."
