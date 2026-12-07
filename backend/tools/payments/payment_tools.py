from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

from ..http_client import api_request, api_request_json


@tool
def list_premiums(
    config: RunnableConfig,
    policy_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List premiums visible to the user, optionally filtered by policy or status."""
    return api_request_json(
        "GET",
        "/premiums",
        config=config,
        params={"policy_id": policy_id, "status": status},
    )


@tool
def get_premium(premium_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Get one premium record."""
    return api_request_json(
        "GET",
        f"/premiums/{premium_id}",
        config=config,
    )


@tool
def create_premium(
    premium_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create a premium schedule entry using an authorized staff token."""
    return api_request_json(
        "POST",
        "/premiums",
        config=config,
        json=premium_data,
    )


@tool
def update_premium(
    premium_id: int,
    premium_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update a premium schedule entry using an authorized staff token."""
    return api_request_json(
        "PATCH",
        f"/premiums/{premium_id}",
        config=config,
        json=premium_data,
    )


@tool
def delete_premium(premium_id: int, config: RunnableConfig) -> str:
    """Delete a premium schedule entry. Requires Admin or Underwriter access."""
    api_request(
        "DELETE",
        f"/premiums/{premium_id}",
        config=config,
    )
    return f"Premium {premium_id} deleted."


@tool
def list_payments(
    config: RunnableConfig,
    policy_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List payments visible to the user, optionally filtered by policy or status."""
    return api_request_json(
        "GET",
        "/payments",
        config=config,
        params={"policy_id": policy_id, "status": status},
    )


@tool
def list_failed_payments(
    config: RunnableConfig,
    policy_id: int | None = None,
) -> list[dict[str, Any]]:
    """List failed payments visible to the authenticated user."""
    return api_request_json(
        "GET",
        "/payments/failed",
        config=config,
        params={"policy_id": policy_id},
    )


@tool
def get_payment(payment_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Get one payment record."""
    return api_request_json(
        "GET",
        f"/payments/{payment_id}",
        config=config,
    )


@tool
def create_payment(
    payment_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create a payment attempt. Set status to Failed to record a failed attempt."""
    return api_request_json(
        "POST",
        "/payments",
        config=config,
        json=payment_data,
    )


@tool
def update_payment(
    payment_id: int,
    payment_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update a payment record using an Admin or Agent token."""
    return api_request_json(
        "PATCH",
        f"/payments/{payment_id}",
        config=config,
        json=payment_data,
    )


@tool
def delete_payment(payment_id: int, config: RunnableConfig) -> str:
    """Delete a payment record. Requires an Admin token."""
    api_request(
        "DELETE",
        f"/payments/{payment_id}",
        config=config,
    )
    return f"Payment {payment_id} deleted."


@tool
def list_payment_receipts(
    payment_id: int,
    config: RunnableConfig,
) -> list[dict[str, Any]]:
    """List receipts for a payment."""
    return api_request_json(
        "GET",
        f"/payments/{payment_id}/receipts",
        config=config,
    )


@tool
def create_payment_receipt(
    payment_id: int,
    receipt_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create a receipt for a payment using an Admin or Agent token."""
    payload = dict(receipt_data)
    payload["payment_id"] = payment_id
    return api_request_json(
        "POST",
        f"/payments/{payment_id}/receipts",
        config=config,
        json=payload,
    )


@tool
def get_payment_receipt(
    receipt_id: int,
    config: RunnableConfig,
) -> dict[str, Any]:
    """Get one payment receipt."""
    return api_request_json(
        "GET",
        f"/payment-receipts/{receipt_id}",
        config=config,
    )


@tool
def update_payment_receipt(
    receipt_id: int,
    receipt_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update a receipt record using an Admin or Agent token."""
    return api_request_json(
        "PATCH",
        f"/payment-receipts/{receipt_id}",
        config=config,
        json=receipt_data,
    )


@tool
def delete_payment_receipt(receipt_id: int, config: RunnableConfig) -> str:
    """Delete a payment receipt. Requires an Admin token."""
    api_request(
        "DELETE",
        f"/payment-receipts/{receipt_id}",
        config=config,
    )
    return f"Payment receipt {receipt_id} deleted."
