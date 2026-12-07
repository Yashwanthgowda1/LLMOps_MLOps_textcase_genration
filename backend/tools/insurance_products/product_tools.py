from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

from ..http_client import api_request, api_request_json


@tool
def list_insurance_products(config: RunnableConfig) -> list[dict[str, Any]]:
    """List insurance products available from the mock API."""
    return api_request_json(
        "GET",
        "/insurance-products",
        config=config,
    )


@tool
def get_insurance_product(
    product_id: int,
    config: RunnableConfig,
) -> dict[str, Any]:
    """Get one insurance product by its ID."""
    return api_request_json(
        "GET",
        f"/insurance-products/{product_id}",
        config=config,
    )


@tool
def create_insurance_product(
    product_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create an insurance product. Requires an Admin token."""
    return api_request_json(
        "POST",
        "/insurance-products",
        config=config,
        json=product_data,
    )


@tool
def update_insurance_product(
    product_id: int,
    product_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update an insurance product. Requires an Admin token."""
    return api_request_json(
        "PATCH",
        f"/insurance-products/{product_id}",
        config=config,
        json=product_data,
    )


@tool
def delete_insurance_product(product_id: int, config: RunnableConfig) -> str:
    """Delete an insurance product. Requires an Admin token."""
    api_request(
        "DELETE",
        f"/insurance-products/{product_id}",
        config=config,
    )
    return f"Insurance product {product_id} deleted."
