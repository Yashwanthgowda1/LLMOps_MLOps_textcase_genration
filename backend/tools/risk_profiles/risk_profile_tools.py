from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

from ..http_client import api_request, api_request_json


@tool
def list_risk_profiles(
    config: RunnableConfig,
    customer_id: int | None = None,
) -> list[dict[str, Any]]:
    """List risk profiles visible to the user, optionally by customer."""
    return api_request_json(
        "GET",
        "/risk-profiles",
        config=config,
        params={"customer_id": customer_id},
    )


@tool
def get_risk_profile(risk_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Get an accessible customer risk profile."""
    return api_request_json(
        "GET",
        f"/risk-profiles/{risk_id}",
        config=config,
    )


@tool
def create_risk_profile(
    risk_profile_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create a risk profile. Requires an Admin, Underwriter, or Assessor token."""
    return api_request_json(
        "POST",
        "/risk-profiles",
        config=config,
        json=risk_profile_data,
    )


@tool
def update_risk_profile(
    risk_id: int,
    risk_profile_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update a risk profile. Requires an Admin, Underwriter, or Assessor token."""
    return api_request_json(
        "PATCH",
        f"/risk-profiles/{risk_id}",
        config=config,
        json=risk_profile_data,
    )


@tool
def delete_risk_profile(risk_id: int, config: RunnableConfig) -> str:
    """Delete a risk profile. Requires an Admin or Underwriter token."""
    api_request(
        "DELETE",
        f"/risk-profiles/{risk_id}",
        config=config,
    )
    return f"Risk profile {risk_id} deleted."
