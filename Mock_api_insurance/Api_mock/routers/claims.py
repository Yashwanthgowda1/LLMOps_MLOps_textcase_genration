import sqlite3
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..Basemodel import (
    ClaimAssessmentCreate,
    ClaimCreate,
    ClaimDocumentCreate,
    ClaimSettlementCreate,
    ClaimUpdate,
)
from ..auth import get_current_user
from .common import (
    accessible_policy_ids,
    create_record,
    delete_record,
    ensure_claim_access,
    ensure_policy_access,
    get_db,
    log_activity,
    require_roles,
    update_record,
) 


router = APIRouter(tags=["Claims"])


def _claim_child(
    connection: sqlite3.Connection,
    table: str,
    id_column: str,
    record_id: int,
    claim_id: int,
) -> sqlite3.Row:
    row = connection.execute(
        f"SELECT * FROM {table} WHERE {id_column} = ? AND claim_id = ?",
        (record_id, claim_id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Claim record not found")
    return row


@router.get("/claims")
def list_claims(
    policy_id: Optional[int] = None,
    claim_status: Optional[str] = Query(default=None, alias="status"),
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    policy_ids = accessible_policy_ids(connection, user)
    if policy_id is not None:
        ensure_policy_access(connection, policy_id, user)
        policy_ids = [policy_id] if policy_id in policy_ids else []
    if not policy_ids:
        return []
    placeholders = ", ".join("?" for _ in policy_ids)
    filter_sql = " AND status = ?" if claim_status else ""
    values = tuple(policy_ids)
    if claim_status:
        values += (claim_status,)
    rows = connection.execute(
        f"""
        SELECT * FROM claims
        WHERE policy_id IN ({placeholders}){filter_sql}
        ORDER BY claim_id
        """,
        values,
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/claims/{claim_id}")
def get_claim(
    claim_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return dict(ensure_claim_access(connection, claim_id, user))


@router.post("/claims", status_code=status.HTTP_201_CREATED)
def create_claim(
    data: ClaimCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    policy = ensure_policy_access(connection, data.policy_id, user)
    if data.customer_id != policy["customer_id"]:
        raise HTTPException(
            status_code=400,
            detail="Claim customer must own the supplied policy",
        )
    record = create_record(connection, "claims", "claim_id", data)
    log_activity(
        connection, user, event_type="CLAIM_SUBMITTED",
        resource_type="CLAIM", resource_id=record["claim_id"],
        status_code=201,
    )
    return record


@router.patch("/claims/{claim_id}")
def update_claim(
    claim_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer", "Assessor")
    current = ensure_claim_access(connection, claim_id, user)
    if user["role"] == "Customer" and "status" in data:
        raise HTTPException(
            status_code=403,
            detail="Customers cannot change claim status",
        )
    record = update_record(
        connection, "claims", "claim_id", claim_id,
        data, ClaimUpdate,
        immutable_fields={"claim_number", "policy_id", "customer_id"},
    )
    log_activity(
        connection, user, event_type="CLAIM_UPDATED",
        resource_type="CLAIM", resource_id=current["claim_id"],
        status_code=200,
    )
    return record


@router.delete("/claims/{claim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_claim(
    claim_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    ensure_claim_access(connection, claim_id, user)
    delete_record(connection, "claims", "claim_id", claim_id)
    log_activity(
        connection, user, event_type="CLAIM_DELETED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=204,
    )


@router.get("/claims/{claim_id}/history")
def get_claim_history(
    claim_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    claim = ensure_claim_access(connection, claim_id, user)
    rows = connection.execute(
        """
        SELECT event_type, outcome, status_code, created_at
        FROM activity_logs
        WHERE resource_type = 'CLAIM' AND resource_id = ?
        ORDER BY created_at, event_id
        """,
        (claim_id,),
    ).fetchall()
    events = [dict(row) for row in rows]
    if not any(event["event_type"] == "CLAIM_SUBMITTED" for event in events):
        events.insert(
            0,
            {
                "event_type": "CLAIM_SUBMITTED",
                "outcome": "SUCCESS",
                "status_code": 201,
                "created_at": claim["created_at"],
            },
        )
    return {"claim_id": claim_id, "events": events}


@router.get("/claims/{claim_id}/health-details")
def get_health_claim_details(
    claim_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    claim = ensure_claim_access(connection, claim_id, user)
    rows = connection.execute(
        "SELECT * FROM health_members WHERE policy_id = ? ORDER BY member_id",
        (claim["policy_id"],),
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/claims/{claim_id}/vehicle-details")
def get_vehicle_claim_details(
    claim_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    claim = ensure_claim_access(connection, claim_id, user)
    rows = connection.execute(
        "SELECT * FROM vehicles WHERE policy_id = ? ORDER BY vehicle_id",
        (claim["policy_id"],),
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/claims/{claim_id}/documents")
def list_claim_documents(
    claim_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_claim_access(connection, claim_id, user)
    rows = connection.execute(
        "SELECT * FROM claim_documents WHERE claim_id = ? ORDER BY doc_id",
        (claim_id,),
    ).fetchall()
    return [dict(row) for row in rows]


@router.post(
    "/claims/{claim_id}/documents",
    status_code=status.HTTP_201_CREATED,
)
def create_claim_document(
    claim_id: int,
    data: ClaimDocumentCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    ensure_claim_access(connection, claim_id, user)
    if data.claim_id != claim_id:
        raise HTTPException(status_code=400, detail="Claim ID does not match URL")
    record = create_record(
        connection, "claim_documents", "doc_id",
        data.model_copy(update={"uploaded_by": user["user_id"]}),
    )
    log_activity(
        connection, user, event_type="CLAIM_DOCUMENT_ADDED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=201,
    )
    return record


@router.get("/claims/{claim_id}/documents/{doc_id}")
def get_claim_document(
    claim_id: int,
    doc_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_claim_access(connection, claim_id, user)
    return dict(_claim_child(connection, "claim_documents", "doc_id", doc_id, claim_id))


@router.patch("/claims/{claim_id}/documents/{doc_id}")
def update_claim_document(
    claim_id: int,
    doc_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent")
    ensure_claim_access(connection, claim_id, user)
    _claim_child(connection, "claim_documents", "doc_id", doc_id, claim_id)
    record = update_record(
        connection, "claim_documents", "doc_id", doc_id,
        data, ClaimDocumentCreate,
        immutable_fields={"claim_id", "uploaded_by"},
    )
    log_activity(
        connection, user, event_type="CLAIM_DOCUMENT_UPDATED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=200,
    )
    return record


@router.delete(
    "/claims/{claim_id}/documents/{doc_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_claim_document(
    claim_id: int,
    doc_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent")
    ensure_claim_access(connection, claim_id, user)
    _claim_child(connection, "claim_documents", "doc_id", doc_id, claim_id)
    delete_record(connection, "claim_documents", "doc_id", doc_id)
    log_activity(
        connection, user, event_type="CLAIM_DOCUMENT_DELETED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=204,
    )


@router.get("/claims/{claim_id}/assessments")
def list_claim_assessments(
    claim_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_claim_access(connection, claim_id, user)
    rows = connection.execute(
        """
        SELECT * FROM claim_assessments
        WHERE claim_id = ?
        ORDER BY assessment_id
        """,
        (claim_id,),
    ).fetchall()
    return [dict(row) for row in rows]


@router.post(
    "/claims/{claim_id}/assessments",
    status_code=status.HTTP_201_CREATED,
)
def create_claim_assessment(
    claim_id: int,
    data: ClaimAssessmentCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Assessor")
    ensure_claim_access(connection, claim_id, user)
    if data.claim_id != claim_id:
        raise HTTPException(status_code=400, detail="Claim ID does not match URL")
    record = create_record(
        connection, "claim_assessments", "assessment_id",
        data.model_copy(update={"assessor_id": user["user_id"]}),
    )
    log_activity(
        connection, user, event_type="CLAIM_ASSESSED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=201,
    )
    return record


@router.get("/claims/{claim_id}/assessments/{assessment_id}")
def get_claim_assessment(
    claim_id: int,
    assessment_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_claim_access(connection, claim_id, user)
    return dict(
        _claim_child(
            connection, "claim_assessments", "assessment_id",
            assessment_id, claim_id,
        )
    )


@router.patch("/claims/{claim_id}/assessments/{assessment_id}")
def update_claim_assessment(
    claim_id: int,
    assessment_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Assessor")
    ensure_claim_access(connection, claim_id, user)
    _claim_child(
        connection, "claim_assessments", "assessment_id",
        assessment_id, claim_id,
    )
    record = update_record(
        connection, "claim_assessments", "assessment_id", assessment_id,
        data, ClaimAssessmentCreate,
        immutable_fields={"claim_id", "assessor_id"},
    )
    log_activity(
        connection, user, event_type="CLAIM_ASSESSMENT_UPDATED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=200,
    )
    return record


@router.delete(
    "/claims/{claim_id}/assessments/{assessment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_claim_assessment(
    claim_id: int,
    assessment_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Assessor")
    ensure_claim_access(connection, claim_id, user)
    _claim_child(
        connection, "claim_assessments", "assessment_id",
        assessment_id, claim_id,
    )
    delete_record(connection, "claim_assessments", "assessment_id", assessment_id)
    log_activity(
        connection, user, event_type="CLAIM_ASSESSMENT_DELETED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=204,
    )


@router.get("/claims/{claim_id}/settlements")
def list_claim_settlements(
    claim_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_claim_access(connection, claim_id, user)
    rows = connection.execute(
        "SELECT * FROM claim_settlements WHERE claim_id = ? ORDER BY settlement_id",
        (claim_id,),
    ).fetchall()
    return [dict(row) for row in rows]


@router.post(
    "/claims/{claim_id}/settlements",
    status_code=status.HTTP_201_CREATED,
)
def create_claim_settlement(
    claim_id: int,
    data: ClaimSettlementCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    ensure_claim_access(connection, claim_id, user)
    if data.claim_id != claim_id:
        raise HTTPException(status_code=400, detail="Claim ID does not match URL")
    record = create_record(
        connection, "claim_settlements", "settlement_id",
        data.model_copy(update={"settled_by": user["user_id"]}),
    )
    log_activity(
        connection, user, event_type="CLAIM_SETTLED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=201,
    )
    return record


@router.get("/claims/{claim_id}/settlements/{settlement_id}")
def get_claim_settlement(
    claim_id: int,
    settlement_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_claim_access(connection, claim_id, user)
    return dict(
        _claim_child(
            connection, "claim_settlements", "settlement_id",
            settlement_id, claim_id,
        )
    )


@router.patch("/claims/{claim_id}/settlements/{settlement_id}")
def update_claim_settlement(
    claim_id: int,
    settlement_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    ensure_claim_access(connection, claim_id, user)
    _claim_child(
        connection, "claim_settlements", "settlement_id",
        settlement_id, claim_id,
    )
    record = update_record(
        connection, "claim_settlements", "settlement_id", settlement_id,
        data, ClaimSettlementCreate,
        immutable_fields={"claim_id", "settled_by"},
    )
    log_activity(
        connection, user, event_type="CLAIM_SETTLEMENT_UPDATED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=200,
    )
    return record


@router.delete(
    "/claims/{claim_id}/settlements/{settlement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_claim_settlement(
    claim_id: int,
    settlement_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    ensure_claim_access(connection, claim_id, user)
    _claim_child(
        connection, "claim_settlements", "settlement_id",
        settlement_id, claim_id,
    )
    delete_record(connection, "claim_settlements", "settlement_id", settlement_id)
    log_activity(
        connection, user, event_type="CLAIM_SETTLEMENT_DELETED",
        resource_type="CLAIM", resource_id=claim_id,
        status_code=204,
    )
