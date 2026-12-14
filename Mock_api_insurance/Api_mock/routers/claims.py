import sqlite3
from datetime import datetime, date
from math import isfinite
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
from ..audit import record_activity
from .common import (
    STAFF_ROLES,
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


def _validate_claim_eligibility(
    connection: sqlite3.Connection,
    policy_id: int,
    incident_date: date,
    claim_amount: float,
) -> None:
    if not isfinite(claim_amount) or claim_amount < 100:
        raise HTTPException(
            status_code=400,
            detail="Claim amount must be at least 100",
        )
    if incident_date > date.today():
        raise HTTPException(
            status_code=400,
            detail="Incident date cannot be in the future",
        )

    policy = connection.execute(
        "SELECT start_date, end_date FROM policies WHERE policy_id = ?",
        (policy_id,),
    ).fetchone()
    date_format = "%y-%m-%d"

    # Convert the strings into datetime objects
    start_date = datetime.strptime(policy["start_date"], date_format)
    end_date = datetime.strptime(policy["end_date"], date_format)
    if not start_date <= incident_date <= end_date:
        raise HTTPException(
            status_code=400,
            detail="Incident date must fall within the policy coverage period",
        )


def _require_claim_approved(
    claim: sqlite3.Row,
    connection: sqlite3.Connection,
    user: dict[str, Any],
) -> None:
    if claim["status"] != "Approved":
        record_activity(
            connection,
            event_type="CLAIM_SETTLEMENT_DENIED",
            outcome="DENIED",
            actor_user_id=user["user_id"],
            resource_type="CLAIM",
            resource_id=claim["claim_id"],
            status_code=400,
        )
        connection.commit()
        raise HTTPException(
            status_code=400,
            detail="Only approved claims can be settled or have settlement details updated",
        )


@router.get("/claims")
def list_claims(
    policy_id: Optional[int] = None,
    claim_status: Optional[str] = Query(default=None, alias="status"),
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    role = user.get("role")
    joins = ""
    filters = []
    values: list[Any] = []

    if role in STAFF_ROLES:
        pass
    elif role == "Agent":
        joins = """
        JOIN policies p ON p.policy_id = claims.policy_id
        JOIN agents a ON a.agent_id = p.agent_id
        """
        filters.append("a.user_id = ?")
        values.append(user["user_id"])
    elif role == "Customer":
        joins = """
        JOIN policies p ON p.policy_id = claims.policy_id
        JOIN customers c ON c.customer_id = p.customer_id
        """
        filters.append("c.user_id = ?")
        values.append(user["user_id"])
    else:
        raise HTTPException(status_code=403, detail="Access denied")

    if policy_id is not None:
        ensure_policy_access(connection, policy_id, user)
        filters.append("claims.policy_id = ?")
        values.append(policy_id)
    if claim_status:
        filters.append("claims.status = ?")
        values.append(claim_status)
    filter_sql = f"WHERE {' AND '.join(filters)}" if filters else ""
    rows = connection.execute(
        f"""
        SELECT claims.* FROM claims
        {joins}
        {filter_sql}
        ORDER BY claims.claim_id
        """,
        tuple(values),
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

    if not isfinite(data.claim_amount) or data.claim_amount < 100:
        record_activity(
            connection,
            event_type="CLAIM_CREATE",
            outcome="DENIED",
            actor_user_id=user["user_id"],
            resource_type="CLAIM",
            status_code=400,
        )
        connection.commit()
        raise HTTPException(
            status_code=400,
            detail="Claim amount must be at least 100",
        )

    _validate_claim_eligibility(
        connection, data.policy_id, data.incident_date, data.claim_amount
    )
    record = create_record(connection, "claims", "claim_id", data)
    log_activity(
        connection,
        user,
        event_type="CLAIM_SUBMITTED",
        resource_type="CLAIM",
        resource_id=record["claim_id"],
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
    if data.get("status") == "Settled":
        if user["role"] != "Admin":
            raise HTTPException(
                status_code=403,
                detail="Only Admins can settle claims",
            )
        raise HTTPException(
            status_code=400,
            detail="Claims must be settled through the settlement endpoint",
        )
    record = update_record(
        connection,
        "claims",
        "claim_id",
        claim_id,
        data,
        ClaimUpdate,
        immutable_fields={"claim_number", "policy_id", "customer_id"},
    )
    log_activity(
        connection,
        user,
        event_type="CLAIM_UPDATED",
        resource_type="CLAIM",
        resource_id=current["claim_id"],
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
        connection,
        user,
        event_type="CLAIM_DELETED",
        resource_type="CLAIM",
        resource_id=claim_id,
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
        connection,
        "claim_documents",
        "doc_id",
        data.model_copy(update={"uploaded_by": user["user_id"]}),
    )
    log_activity(
        connection,
        user,
        event_type="CLAIM_DOCUMENT_ADDED",
        resource_type="CLAIM",
        resource_id=claim_id,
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
        connection,
        "claim_documents",
        "doc_id",
        doc_id,
        data,
        ClaimDocumentCreate,
        immutable_fields={"claim_id", "uploaded_by"},
    )
    log_activity(
        connection,
        user,
        event_type="CLAIM_DOCUMENT_UPDATED",
        resource_type="CLAIM",
        resource_id=claim_id,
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
        connection,
        user,
        event_type="CLAIM_DOCUMENT_DELETED",
        resource_type="CLAIM",
        resource_id=claim_id,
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
        connection,
        "claim_assessments",
        "assessment_id",
        data.model_copy(update={"assessor_id": user["user_id"]}),
    )
    log_activity(
        connection,
        user,
        event_type="CLAIM_ASSESSED",
        resource_type="CLAIM",
        resource_id=claim_id,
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
            connection,
            "claim_assessments",
            "assessment_id",
            assessment_id,
            claim_id,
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
        connection,
        "claim_assessments",
        "assessment_id",
        assessment_id,
        claim_id,
    )
    record = update_record(
        connection,
        "claim_assessments",
        "assessment_id",
        assessment_id,
        data,
        ClaimAssessmentCreate,
        immutable_fields={"claim_id", "assessor_id"},
    )
    log_activity(
        connection,
        user,
        event_type="CLAIM_ASSESSMENT_UPDATED",
        resource_type="CLAIM",
        resource_id=claim_id,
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
        connection,
        "claim_assessments",
        "assessment_id",
        assessment_id,
        claim_id,
    )
    delete_record(connection, "claim_assessments", "assessment_id", assessment_id)
    log_activity(
        connection,
        user,
        event_type="CLAIM_ASSESSMENT_DELETED",
        resource_type="CLAIM",
        resource_id=claim_id,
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
    claim = ensure_claim_access(connection, claim_id, user)
    if data.claim_id != claim_id:
        raise HTTPException(status_code=400, detail="Claim ID does not match URL")
    _require_claim_approved(claim, connection, user)
    _validate_claim_eligibility(
        connection,
        claim["policy_id"],
        date.fromisoformat(claim["incident_date"]),
        claim["claim_amount"],
    )
    if (
        not isfinite(data.settled_amount)
        or data.settled_amount <= 0
        or data.settled_amount > claim["claim_amount"]
    ):
        raise HTTPException(
            status_code=400,
            detail="Settlement amount must be greater than 0 and no more than the claim amount",
        )
    record = create_record(
        connection,
        "claim_settlements",
        "settlement_id",
        data.model_copy(update={"settled_by": user["user_id"]}),
    )
    connection.execute(
        "UPDATE claims SET status = 'Settled', last_updated = CURRENT_TIMESTAMP "
        "WHERE claim_id = ?",
        (claim_id,),
    )
    log_activity(
        connection,
        user,
        event_type="CLAIM_SETTLED",
        resource_type="CLAIM",
        resource_id=claim_id,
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
            connection,
            "claim_settlements",
            "settlement_id",
            settlement_id,
            claim_id,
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
    claim = ensure_claim_access(connection, claim_id, user)
    _claim_child(
        connection,
        "claim_settlements",
        "settlement_id",
        settlement_id,
        claim_id,
    )
    _require_claim_approved(claim, connection, user)
    record = update_record(
        connection,
        "claim_settlements",
        "settlement_id",
        settlement_id,
        data,
        ClaimSettlementCreate,
        immutable_fields={"claim_id", "settled_by"},
    )
    log_activity(
        connection,
        user,
        event_type="CLAIM_SETTLEMENT_UPDATED",
        resource_type="CLAIM",
        resource_id=claim_id,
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
        connection,
        "claim_settlements",
        "settlement_id",
        settlement_id,
        claim_id,
    )
    delete_record(connection, "claim_settlements", "settlement_id", settlement_id)
    log_activity(
        connection,
        user,
        event_type="CLAIM_SETTLEMENT_DELETED",
        resource_type="CLAIM",
        resource_id=claim_id,
        status_code=204,
    )
