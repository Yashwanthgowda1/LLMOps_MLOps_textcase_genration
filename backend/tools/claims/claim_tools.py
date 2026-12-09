from typing import Any

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig

from ..http_client import api_request, api_request_json


@tool
def list_claims(
    config: RunnableConfig,
    policy_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List claims visible to the user, optionally filtered by policy or status."""
    return api_request_json(
        "GET",
        "/claims",
        config=config,
        params={"policy_id": policy_id, "status": status},
    )


@tool
def get_claim(claim_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Get a claim the authenticated user is authorized to access."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}",
        config=config,
    )


@tool
def create_claim(
    claim_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Submit a claim against a policy accessible to the authenticated user."""
    return api_request_json(
        "POST",
        "/claims",
        config=config,
        json=claim_data,
    )


@tool
def update_claim(
    claim_id: int,
    claim_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update an accessible claim; changing its status requires staff permissions."""
    return api_request_json(
        "PATCH",
        f"/claims/{claim_id}",
        config=config,
        json=claim_data,
    )


@tool
def delete_claim(claim_id: int, config: RunnableConfig) -> str:
    """Delete a claim. Requires an Admin token."""
    
    api_request("DELETE", f"/claims/{claim_id}", config=config)
    return f"Claim {claim_id} deleted."


@tool
def get_claim_history(claim_id: int, config: RunnableConfig) -> dict[str, Any]:
    """Get the recorded activity history for a claim."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}/history",
        config=config,
    )


@tool
def get_health_claim_details(
    claim_id: int,
    config: RunnableConfig,
) -> list[dict[str, Any]]:
    """Get health members associated with the policy for a claim."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}/health-details",
        config=config,
    )


@tool
def get_vehicle_claim_details(
    claim_id: int,
    config: RunnableConfig,
) -> list[dict[str, Any]]:
    """Get vehicles associated with the policy for a claim."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}/vehicle-details",
        config=config,
    )


@tool
def list_claim_documents(
    claim_id: int,
    config: RunnableConfig,
) -> list[dict[str, Any]]:
    """List documents attached to a claim."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}/documents",
        config=config,
    )


@tool
def create_claim_document(
    claim_id: int,
    document_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Attach document metadata to a claim."""
    payload = dict(document_data)
    payload["claim_id"] = claim_id
    return api_request_json(
        "POST",
        f"/claims/{claim_id}/documents",
        config=config,
        json=payload,
    )


@tool
def get_claim_document(
    claim_id: int,
    doc_id: int,
    config: RunnableConfig,
) -> dict[str, Any]:
    """Get one document attached to a claim."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}/documents/{doc_id}",
        config=config,
    )


@tool
def update_claim_document(
    claim_id: int,
    doc_id: int,
    payload: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update claim document metadata using an authorized staff token."""
    return api_request_json(
        "PATCH",
        f"/claims/{claim_id}/documents/{doc_id}",
        config=config,
        json=payload,
    )


@tool
def delete_claim_document(
    claim_id: int,
    doc_id: int,
    config: RunnableConfig,
) -> str:
    """Delete a claim document. Requires an Admin or Agent token."""
    api_request(
        "DELETE",
        f"/claims/{claim_id}/documents/{doc_id}",
        config=config,
    )
    return f"Claim document {doc_id} deleted."


@tool
def list_claim_assessments(
    claim_id: int,
    config: RunnableConfig,
) -> list[dict[str, Any]]:
    """List assessments for a claim."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}/assessments",
        config=config,
    )


@tool
def create_claim_assessment(
    claim_id: int,
    assessment_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Create an assessment for a claim. Requires an Admin or Assessor token."""
    payload = dict(assessment_data)
    payload["claim_id"] = claim_id
    return api_request_json(
        "POST",
        f"/claims/{claim_id}/assessments",
        config=config,
        json=payload,
    )


@tool
def get_claim_assessment(
    claim_id: int,
    assessment_id: int,
    config: RunnableConfig,
) -> dict[str, Any]:
    """Get one assessment for a claim."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}/assessments/{assessment_id}",
        config=config,
    )


@tool
def update_claim_assessment(
    claim_id: int,
    assessment_id: int,
    assessment_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update an assessment. Requires an Admin or Assessor token."""
    return api_request_json(
        "PATCH",
        f"/claims/{claim_id}/assessments/{assessment_id}",
        config=config,
        json=assessment_data,
    )


@tool
def delete_claim_assessment(
    claim_id: int,
    assessment_id: int,
    config: RunnableConfig,
) -> str:
    """Delete an assessment. Requires an Admin or Assessor token."""
    api_request(
        "DELETE",
        f"/claims/{claim_id}/assessments/{assessment_id}",
        config=config,
    )
    return f"Claim assessment {assessment_id} deleted."


@tool
def list_claim_settlements(
    claim_id: int,
    config: RunnableConfig,
) -> list[dict[str, Any]]:
    """List settlements for a claim."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}/settlements",
        config=config,
    )


@tool
def create_claim_settlement(
    claim_id: int,
    settlement_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Settle a claim. Requires an Admin token."""
    payload = dict(settlement_data)
    payload["claim_id"] = claim_id
    return api_request_json(
        "POST",
        f"/claims/{claim_id}/settlements",
        config=config,
        json=payload,
    )


@tool
def get_claim_settlement(
    claim_id: int,
    settlement_id: int,
    config: RunnableConfig,
) -> dict[str, Any]:
    """Get one settlement for a claim."""
    return api_request_json(
        "GET",
        f"/claims/{claim_id}/settlements/{settlement_id}",
        config=config,
    )


@tool
def update_claim_settlement(
    claim_id: int,
    settlement_id: int,
    settlement_data: dict[str, Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Update a claim settlement. Requires an Admin token."""
    return api_request_json(
        "PATCH",
        f"/claims/{claim_id}/settlements/{settlement_id}",
        config=config,
        json=settlement_data,
    )


@tool
def delete_claim_settlement(
    claim_id: int,
    settlement_id: int,
    config: RunnableConfig,
) -> str:
    """Delete a claim settlement. Requires an Admin token."""
    api_request(
        "DELETE",
        f"/claims/{claim_id}/settlements/{settlement_id}",
        config=config,
    )
    return f"Claim settlement {settlement_id} deleted."
