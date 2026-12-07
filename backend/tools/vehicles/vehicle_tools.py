from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

from ..http_client import api_request, api_request_json


@tool
def list_vehicles(
    config: RunnableConfig,
    policy_id: int | None = None,
) -> list[dict[str, Any]]:
    """List vehicles for policies visible to the user."""
    return api_request_json(
        "GET",
        "/vehicles",
        config=config,
        params={"policy_id": policy_id},
    )


@tool
def get_vehicle(vehicle_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Get one vehicle associated with an accessible policy."""
    return api_request_json(
        "GET",
        f"/vehicles/{vehicle_id}",
        config=config,
    )


@tool
def create_vehicle(
    vehicle_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Add a vehicle to a policy owned by or assigned to the user."""
    return api_request_json(
        "POST",
        "/vehicles",
        config=config,
        json=vehicle_data,
    )


@tool
def update_vehicle(
    vehicle_id: int,
    vehicle_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update an accessible vehicle record."""
    return api_request_json(
        "PATCH",
        f"/vehicles/{vehicle_id}",
        config=config,
        json=vehicle_data,
    )


@tool
def delete_vehicle(vehicle_id: int, config: RunnableConfig) -> str:
    """Delete a vehicle attached to an accessible policy."""
    api_request(
        "DELETE",
        f"/vehicles/{vehicle_id}",
        config=config,
    )
    return f"Vehicle {vehicle_id} deleted."
