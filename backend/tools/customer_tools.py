from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

from .http_client import api_request, api_request_json, verify_backend_url


@tool("verify_baseurl")
def verify_baseurl() -> str:
    """Check that BASEURL is configured and the backend API is reachable."""
    return verify_backend_url()


@tool
def login_customer(username: str, password: str) -> dict[str, Any]:
    """Log in to the mock API and return its existing bearer access token."""
    return api_request_json(
        "POST",
        "/login",
        data={"username": username, "password": password},
    )


@tool
def get_customer(customer_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Retrieve a customer profile using the mock API bearer token."""
    return api_request_json(
        "GET",
        f"/customers/{customer_id}",
        config=config,
    )


@tool
def create_customer(
    customer_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create a customer profile using the mock API bearer token."""
    return api_request_json(
        "POST",
        "/customers",
        config=config,
        json=customer_data,
    )


@tool
def update_customer(
    customer_id: int,
    customer_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update a customer profile using the mock API bearer token."""
    return api_request_json(
        "PUT",
        f"/customers/{customer_id}",
        config=config,
        json=customer_data,
    )


@tool
def delete_customer(customer_id: int, config: RunnableConfig) -> str:
    """Delete a customer profile using an Admin bearer token."""
    api_request(
        "DELETE",
        f"/customers/{customer_id}",
        config=config,
    )
    return f"Customer {customer_id} deleted successfully."
