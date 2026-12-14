from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

# use to take value from runtime inject

from ..http_client import api_request, api_request_json


@tool
def list_documents(
    config: RunnableConfig,
    entity_type: str | None = None,
    entity_id: int | None = None,
) -> list[dict[str, Any]]:
    """List documents visible to the user, optionally by entity."""
    return api_request_json(
        "GET",
        "/documents",
        config=config,
        params={"entity_type": entity_type, "entity_id": entity_id},
    )


@tool
def get_document(doc_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Get document metadata for an entity the user can access."""
    return api_request_json(
        "GET",
        f"/documents/{doc_id}",
        config=config,
    )


@tool
def create_document(
    document_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create document metadata for an accessible policy, claim, customer, or payment."""
    return api_request_json(
        "POST",
        "/documents",
        config=config,
        json=document_data,
    )


@tool
def update_document(
    doc_id: int,
    document_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update document metadata without changing its linked entity."""
    return api_request_json(
        "PATCH",
        f"/documents/{doc_id}",
        config=config,
        json=document_data,
    )


@tool
def delete_document(doc_id: int, config: RunnableConfig) -> str:
    """Delete document metadata for an accessible entity."""
    api_request(
        "DELETE",
        f"/documents/{doc_id}",
        config=config,
    )
    return f"Document {doc_id} deleted."
