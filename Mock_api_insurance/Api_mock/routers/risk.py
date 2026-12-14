import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from ..Basemodel import RiskProfileCreate, UnderwritingDecisionCreate
from ..auth import get_current_user
from .common import (
    STAFF_ROLES,
    create_record,
    delete_record,
    ensure_customer_access,
    ensure_policy_access,
    get_db,
    log_activity,
    require_roles,
    update_record,
)

router = APIRouter(tags=["Risk and underwriting"])


def _accessible_customer_ids(
    connection: sqlite3.Connection,
    user: dict,
) -> list[int]:
    role = user.get("role")
    if role in STAFF_ROLES:
        rows = connection.execute(
            "SELECT customer_id FROM customers ORDER BY customer_id"
        ).fetchall()
    elif role == "Agent":
        rows = connection.execute(
            """
            SELECT DISTINCT p.customer_id
            FROM policies p
            JOIN agents a ON a.agent_id = p.agent_id
            WHERE a.user_id = ?
            ORDER BY p.customer_id
            """,
            (user["user_id"],),
        ).fetchall()
    elif role == "Customer":
        rows = connection.execute(
            "SELECT customer_id FROM customers WHERE user_id = ?",
            (user["user_id"],),
        ).fetchall()
    else:
        raise HTTPException(status_code=403, detail="Access denied")
    return [row["customer_id"] for row in rows]


@router.get("/risk-profiles")
def list_risk_profiles(
    customer_id: int | None = None,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    customer_ids = _accessible_customer_ids(connection, user)
    if customer_id is not None:
        ensure_customer_access(connection, customer_id, user)
        customer_ids = [customer_id] if customer_id in customer_ids else []
    if not customer_ids:
        return []
    placeholders = ", ".join("?" for _ in customer_ids)
    rows = connection.execute(
        f"""
        SELECT * FROM risk_profiles
        WHERE customer_id IN ({placeholders})
        ORDER BY risk_id
        """,
        customer_ids,
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/risk-profiles/{risk_id}")
def get_risk_profile(
    risk_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    row = connection.execute(
        "SELECT * FROM risk_profiles WHERE risk_id = ?",
        (risk_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Risk profile not found")
    ensure_customer_access(connection, row["customer_id"], user)
    return dict(row)


@router.post("/risk-profiles", status_code=status.HTTP_201_CREATED)
def create_risk_profile(
    data: RiskProfileCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Underwriter", "Assessor")
    ensure_customer_access(connection, data.customer_id, user)
    record = create_record(
        connection,
        "risk_profiles",
        "risk_id",
        data.model_copy(update={"assessed_by": user["user_id"]}),
    )
    log_activity(
        connection,
        user,
        event_type="RISK_PROFILE_CREATE",
        resource_type="RISK_PROFILE",
        resource_id=record["risk_id"],
        status_code=201,
    )
    return record


@router.patch("/risk-profiles/{risk_id}")
def update_risk_profile(
    risk_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Underwriter", "Assessor")
    current = connection.execute(
        "SELECT customer_id FROM risk_profiles WHERE risk_id = ?",
        (risk_id,),
    ).fetchone()
    if current is None:
        raise HTTPException(status_code=404, detail="Risk profile not found")
    ensure_customer_access(connection, current["customer_id"], user)
    record = update_record(
        connection,
        "risk_profiles",
        "risk_id",
        risk_id,
        data,
        RiskProfileCreate,
        immutable_fields={"customer_id", "assessed_by"},
    )
    log_activity(
        connection,
        user,
        event_type="RISK_PROFILE_UPDATE",
        resource_type="RISK_PROFILE",
        resource_id=risk_id,
        status_code=200,
    )
    return record


@router.delete("/risk-profiles/{risk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_risk_profile(
    risk_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Underwriter")
    row = connection.execute(
        "SELECT customer_id FROM risk_profiles WHERE risk_id = ?",
        (risk_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Risk profile not found")
    ensure_customer_access(connection, row["customer_id"], user)
    delete_record(connection, "risk_profiles", "risk_id", risk_id)
    log_activity(
        connection,
        user,
        event_type="RISK_PROFILE_DELETE",
        resource_type="RISK_PROFILE",
        resource_id=risk_id,
        status_code=204,
    )


@router.get("/underwriting-decisions")
def list_underwriting_decisions(
    policy_id: int | None = None,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Underwriter")
    if policy_id is not None:
        row = connection.execute(
            "SELECT 1 FROM policies WHERE policy_id = ?",
            (policy_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Policy not found")
        rows = connection.execute(
            """
            SELECT * FROM underwriting_decisions
            WHERE policy_id = ?
            ORDER BY decision_id
            """,
            (policy_id,),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT * FROM underwriting_decisions ORDER BY decision_id"
        ).fetchall()
    return [dict(row) for row in rows]


@router.get("/underwriting-decisions/{decision_id}")
def get_underwriting_decision(
    decision_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Underwriter")
    row = connection.execute(
        "SELECT * FROM underwriting_decisions WHERE decision_id = ?",
        (decision_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Underwriting decision not found")
    return dict(row)


@router.post(
    "/underwriting-decisions",
    status_code=status.HTTP_201_CREATED,
)
def create_underwriting_decision(
    data: UnderwritingDecisionCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Underwriter")
    ensure_policy_access(connection, data.policy_id, user)
    record = create_record(
        connection,
        "underwriting_decisions",
        "decision_id",
        data.model_copy(update={"underwriter_id": user["user_id"]}),
    )
    log_activity(
        connection,
        user,
        event_type="UNDERWRITING_DECISION_CREATE",
        resource_type="UNDERWRITING_DECISION",
        resource_id=record["decision_id"],
        status_code=201,
    )
    return record


@router.patch("/underwriting-decisions/{decision_id}")
def update_underwriting_decision(
    decision_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Underwriter")
    current = connection.execute(
        "SELECT policy_id FROM underwriting_decisions WHERE decision_id = ?",
        (decision_id,),
    ).fetchone()
    if current is None:
        raise HTTPException(status_code=404, detail="Underwriting decision not found")
    ensure_policy_access(connection, current["policy_id"], user)
    record = update_record(
        connection,
        "underwriting_decisions",
        "decision_id",
        decision_id,
        data,
        UnderwritingDecisionCreate,
        immutable_fields={"policy_id", "underwriter_id"},
    )
    log_activity(
        connection,
        user,
        event_type="UNDERWRITING_DECISION_UPDATE",
        resource_type="UNDERWRITING_DECISION",
        resource_id=decision_id,
        status_code=200,
    )
    return record


@router.delete(
    "/underwriting-decisions/{decision_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_underwriting_decision(
    decision_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    row = connection.execute(
        "SELECT policy_id FROM underwriting_decisions WHERE decision_id = ?",
        (decision_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Underwriting decision not found")
    ensure_policy_access(connection, row["policy_id"], user)
    delete_record(connection, "underwriting_decisions", "decision_id", decision_id)
    log_activity(
        connection,
        user,
        event_type="UNDERWRITING_DECISION_DELETE",
        resource_type="UNDERWRITING_DECISION",
        resource_id=decision_id,
        status_code=204,
    )
