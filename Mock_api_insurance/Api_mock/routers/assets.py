import sqlite3
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..Basemodel import DocumentCreate, HealthMemberCreate, VehicleCreate
from ..auth import get_current_user
from .common import (
    STAFF_ROLES,
    accessible_policy_ids,
    create_record,
    delete_record,
    ensure_claim_access,
    ensure_customer_access,
    ensure_policy_access,
    get_db,
    log_activity,
    require_roles,
    update_record,
)

router = APIRouter(tags=["Vehicles, health members, and documents"])


def _policy_for_record(
    connection: sqlite3.Connection,
    table: str,
    id_column: str,
    record_id: int,
) -> int:
    row = connection.execute(
        f"SELECT policy_id FROM {table} WHERE {id_column} = ?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return row["policy_id"]


def _list_policy_records(
    connection: sqlite3.Connection,
    table: str,
    id_column: str,
    policy_ids: list[int],
    policy_id: Optional[int],
    user: dict,
):
    if policy_id is not None:
        ensure_policy_access(connection, policy_id, user)
        policy_ids = [policy_id] if policy_id in policy_ids else []
    if not policy_ids:
        return []
    placeholders = ", ".join("?" for _ in policy_ids)
    rows = connection.execute(
        f"""
        SELECT * FROM {table}
        WHERE policy_id IN ({placeholders})
        ORDER BY {id_column}
        """,
        policy_ids,
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/vehicles")
def list_vehicles(
    policy_id: Optional[int] = None,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return _list_policy_records(
        connection,
        "vehicles",
        "vehicle_id",
        accessible_policy_ids(connection, user),
        policy_id,
        user,
    )


@router.get("/vehicles/{vehicle_id}")
def get_vehicle(
    vehicle_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_policy_access(
        connection,
        _policy_for_record(connection, "vehicles", "vehicle_id", vehicle_id),
        user,
    )
    row = connection.execute(
        "SELECT * FROM vehicles WHERE vehicle_id = ?",
        (vehicle_id,),
    ).fetchone()
    return dict(row)


@router.post("/vehicles", status_code=status.HTTP_201_CREATED)
def create_vehicle(
    data: VehicleCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    ensure_policy_access(connection, data.policy_id, user)
    record = create_record(connection, "vehicles", "vehicle_id", data)
    log_activity(
        connection,
        user,
        event_type="VEHICLE_CREATE",
        resource_type="VEHICLE",
        resource_id=record["vehicle_id"],
        status_code=201,
    )
    return record


@router.patch("/vehicles/{vehicle_id}")
def update_vehicle(
    vehicle_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    ensure_policy_access(
        connection,
        _policy_for_record(connection, "vehicles", "vehicle_id", vehicle_id),
        user,
    )
    record = update_record(
        connection,
        "vehicles",
        "vehicle_id",
        vehicle_id,
        data,
        VehicleCreate,
        immutable_fields={"policy_id"},
    )
    log_activity(
        connection,
        user,
        event_type="VEHICLE_UPDATE",
        resource_type="VEHICLE",
        resource_id=vehicle_id,
        status_code=200,
    )
    return record


@router.delete("/vehicles/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vehicle(
    vehicle_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    ensure_policy_access(
        connection,
        _policy_for_record(connection, "vehicles", "vehicle_id", vehicle_id),
        user,
    )
    delete_record(connection, "vehicles", "vehicle_id", vehicle_id)
    log_activity(
        connection,
        user,
        event_type="VEHICLE_DELETE",
        resource_type="VEHICLE",
        resource_id=vehicle_id,
        status_code=204,
    )


@router.get("/health-members")
def list_health_members(
    policy_id: Optional[int] = None,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return _list_policy_records(
        connection,
        "health_members",
        "member_id",
        accessible_policy_ids(connection, user),
        policy_id,
        user,
    )


@router.get("/health-members/{member_id}")
def get_health_member(
    member_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_policy_access(
        connection,
        _policy_for_record(connection, "health_members", "member_id", member_id),
        user,
    )
    row = connection.execute(
        "SELECT * FROM health_members WHERE member_id = ?",
        (member_id,),
    ).fetchone()
    return dict(row)


@router.post("/health-members", status_code=status.HTTP_201_CREATED)
def create_health_member(
    data: HealthMemberCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    ensure_policy_access(connection, data.policy_id, user)
    record = create_record(connection, "health_members", "member_id", data)
    log_activity(
        connection,
        user,
        event_type="HEALTH_MEMBER_CREATE",
        resource_type="HEALTH_MEMBER",
        resource_id=record["member_id"],
        status_code=201,
    )
    return record


@router.patch("/health-members/{member_id}")
def update_health_member(
    member_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    ensure_policy_access(
        connection,
        _policy_for_record(connection, "health_members", "member_id", member_id),
        user,
    )
    record = update_record(
        connection,
        "health_members",
        "member_id",
        member_id,
        data,
        HealthMemberCreate,
        immutable_fields={"policy_id"},
    )
    log_activity(
        connection,
        user,
        event_type="HEALTH_MEMBER_UPDATE",
        resource_type="HEALTH_MEMBER",
        resource_id=member_id,
        status_code=200,
    )
    return record


@router.delete("/health-members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_health_member(
    member_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    ensure_policy_access(
        connection,
        _policy_for_record(connection, "health_members", "member_id", member_id),
        user,
    )
    delete_record(connection, "health_members", "member_id", member_id)
    log_activity(
        connection,
        user,
        event_type="HEALTH_MEMBER_DELETE",
        resource_type="HEALTH_MEMBER",
        resource_id=member_id,
        status_code=204,
    )


def _ensure_document_entity_access(
    connection: sqlite3.Connection,
    entity_type: str,
    entity_id: int,
    user: dict,
) -> None:
    if entity_type == "Policy":
        ensure_policy_access(connection, entity_id, user)
    elif entity_type == "Claim":
        ensure_claim_access(connection, entity_id, user)
    elif entity_type == "Customer":
        ensure_customer_access(connection, entity_id, user)
    elif entity_type == "Payment":
        policy_id = _policy_for_record(connection, "payments", "payment_id", entity_id)
        ensure_policy_access(connection, policy_id, user)
    else:
        raise HTTPException(status_code=400, detail="Unsupported document entity type")


def _accessible_customer_ids(
    connection: sqlite3.Connection,
    user: dict,
) -> list[int]:
    if user.get("role") in STAFF_ROLES:
        rows = connection.execute("SELECT customer_id FROM customers").fetchall()
    elif user.get("role") == "Customer":
        rows = connection.execute(
            "SELECT customer_id FROM customers WHERE user_id = ?",
            (user["user_id"],),
        ).fetchall()
    elif user.get("role") == "Agent":
        rows = connection.execute(
            """
            SELECT DISTINCT p.customer_id
            FROM policies p
            JOIN agents a ON a.agent_id = p.agent_id
            WHERE a.user_id = ?
            """,
            (user["user_id"],),
        ).fetchall()
    else:
        raise HTTPException(status_code=403, detail="Access denied")
    return [row["customer_id"] for row in rows]


def _sql_in(values: list[int]) -> tuple[str, tuple[int, ...]]:
    if not values:
        return "NULL", ()
    return ", ".join("?" for _ in values), tuple(values)


@router.get("/documents")
def list_documents(
    entity_type: Optional[str] = Query(default=None),
    entity_id: Optional[int] = Query(default=None),
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    if (entity_type is None) != (entity_id is None):
        raise HTTPException(
            status_code=400,
            detail="Provide both entity_type and entity_id, or neither",
        )
    if entity_type is not None:
        _ensure_document_entity_access(connection, entity_type, entity_id, user)
        rows = connection.execute(
            """
            SELECT * FROM documents
            WHERE entity_type = ? AND entity_id = ?
            ORDER BY doc_id
            """,
            (entity_type, entity_id),
        ).fetchall()
        return [dict(row) for row in rows]

    if user.get("role") in STAFF_ROLES:
        rows = connection.execute("SELECT * FROM documents ORDER BY doc_id").fetchall()
        return [dict(row) for row in rows]

    policy_ids = accessible_policy_ids(connection, user)
    customer_ids = _accessible_customer_ids(connection, user)
    policy_in, policy_values = _sql_in(policy_ids)
    customer_in, customer_values = _sql_in(customer_ids)
    rows = connection.execute(
        f"""
        SELECT * FROM documents
        WHERE
            (entity_type = 'Policy' AND entity_id IN ({policy_in}))
            OR (entity_type = 'Claim' AND entity_id IN (
                SELECT claim_id FROM claims WHERE policy_id IN ({policy_in})
            ))
            OR (entity_type = 'Customer' AND entity_id IN ({customer_in}))
            OR (entity_type = 'Payment' AND entity_id IN (
                SELECT payment_id FROM payments WHERE policy_id IN ({policy_in})
            ))
        ORDER BY doc_id
        """,
        policy_values + policy_values + customer_values + policy_values,
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/documents/{doc_id}")
def get_document(
    doc_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    row = connection.execute(
        "SELECT * FROM documents WHERE doc_id = ?",
        (doc_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found")
    _ensure_document_entity_access(
        connection, row["entity_type"], row["entity_id"], user
    )
    return dict(row)


@router.post("/documents", status_code=status.HTTP_201_CREATED)
def create_document(
    data: DocumentCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    _ensure_document_entity_access(connection, data.entity_type, data.entity_id, user)
    record = create_record(
        connection,
        "documents",
        "doc_id",
        data.model_copy(update={"uploaded_by": user["user_id"]}),
    )
    log_activity(
        connection,
        user,
        event_type="DOCUMENT_CREATE",
        resource_type="DOCUMENT",
        resource_id=record["doc_id"],
        status_code=201,
    )
    return record


@router.patch("/documents/{doc_id}")
def update_document(
    doc_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    current = connection.execute(
        "SELECT entity_type, entity_id FROM documents WHERE doc_id = ?",
        (doc_id,),
    ).fetchone()
    if current is None:
        raise HTTPException(status_code=404, detail="Document not found")
    _ensure_document_entity_access(
        connection, current["entity_type"], current["entity_id"], user
    )
    record = update_record(
        connection,
        "documents",
        "doc_id",
        doc_id,
        data,
        DocumentCreate,
        immutable_fields={"entity_type", "entity_id", "uploaded_by"},
    )
    log_activity(
        connection,
        user,
        event_type="DOCUMENT_UPDATE",
        resource_type="DOCUMENT",
        resource_id=doc_id,
        status_code=200,
    )
    return record


@router.delete("/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    current = connection.execute(
        "SELECT entity_type, entity_id FROM documents WHERE doc_id = ?",
        (doc_id,),
    ).fetchone()
    if current is None:
        raise HTTPException(status_code=404, detail="Document not found")
    _ensure_document_entity_access(
        connection, current["entity_type"], current["entity_id"], user
    )
    delete_record(connection, "documents", "doc_id", doc_id)
    log_activity(
        connection,
        user,
        event_type="DOCUMENT_DELETE",
        resource_type="DOCUMENT",
        resource_id=doc_id,
        status_code=204,
    )
