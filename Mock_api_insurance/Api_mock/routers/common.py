import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from typing import Any, Type

from fastapi import HTTPException, status
from pydantic import BaseModel, ValidationError

from ..audit import record_activity
from ..database import get_connection


STAFF_ROLES = {"Admin", "Underwriter", "Assessor"}


@contextmanager
def connection_scope():
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()


def get_db():
    with connection_scope() as connection:
        yield connection


def row_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def require_roles(user: dict[str, Any], *roles: str) -> None:
    if user.get("role") not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Required role: {list(roles)}",
        )


def accessible_policy_ids(
    connection: sqlite3.Connection,
    user: dict[str, Any],
) -> list[int]:
    role = user.get("role")
    if role in STAFF_ROLES:
        rows = connection.execute(
            "SELECT policy_id FROM policies ORDER BY policy_id"
        ).fetchall()
    elif role == "Agent":
        rows = connection.execute(
            """
            SELECT p.policy_id
            FROM policies p
            JOIN agents a ON a.agent_id = p.agent_id
            WHERE a.user_id = ?
            ORDER BY p.policy_id
            """,
            (user["user_id"],),
        ).fetchall()
    elif role == "Customer":
        rows = connection.execute(
            """
            SELECT p.policy_id
            FROM policies p
            JOIN customers c ON c.customer_id = p.customer_id
            WHERE c.user_id = ?
            ORDER BY p.policy_id
            """,
            (user["user_id"],),
        ).fetchall()
    else:
        raise HTTPException(status_code=403, detail="Access denied")
    return [row["policy_id"] for row in rows]


def ensure_policy_access(
    connection: sqlite3.Connection,
    policy_id: int,
    user: dict[str, Any],
) -> sqlite3.Row:
    policy = connection.execute(
        "SELECT policy_id, customer_id, agent_id FROM policies WHERE policy_id = ?",
        (policy_id,),
    ).fetchone()
    if policy is None:
        raise HTTPException(status_code=404, detail="Policy not found")

    role = user.get("role")
    if role in STAFF_ROLES:
        return policy
    if role == "Agent":
        assigned = connection.execute(
            "SELECT 1 FROM agents WHERE agent_id = ? AND user_id = ?",
            (policy["agent_id"], user["user_id"]),
        ).fetchone()
        if assigned:
            return policy
    elif role == "Customer":
        owner = connection.execute(
            "SELECT 1 FROM customers WHERE customer_id = ? AND user_id = ?",
            (policy["customer_id"], user["user_id"]),
        ).fetchone()
        if owner:
            return policy
    raise HTTPException(status_code=403, detail="Access denied")


def ensure_customer_access(
    connection: sqlite3.Connection,
    customer_id: int,
    user: dict[str, Any],
) -> sqlite3.Row:
    customer = connection.execute(
        "SELECT customer_id, user_id FROM customers WHERE customer_id = ?",
        (customer_id,),
    ).fetchone()
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")

    role = user.get("role")
    if role in STAFF_ROLES:
        return customer
    if role == "Customer" and customer["user_id"] == user["user_id"]:
        return customer
    if role == "Agent":
        assigned = connection.execute(
            """
            SELECT 1
            FROM policies p
            JOIN agents a ON a.agent_id = p.agent_id
            WHERE p.customer_id = ? AND a.user_id = ?
            LIMIT 1
            """,
            (customer_id, user["user_id"]),
        ).fetchone()
        if assigned:
            return customer
    raise HTTPException(status_code=403, detail="Access denied")


def ensure_claim_access(
    connection: sqlite3.Connection,
    claim_id: int,
    user: dict[str, Any],
) -> sqlite3.Row:
    claim = connection.execute(
        "SELECT * FROM claims WHERE claim_id = ?",
        (claim_id,),
    ).fetchone()
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    ensure_policy_access(connection, claim["policy_id"], user)
    return claim


def _db_value(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def _validated(model: Type[BaseModel], values: dict[str, Any]) -> BaseModel:
    try:
        return model.model_validate(values)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors(),
        ) from exc


def create_record(
    connection: sqlite3.Connection,
    table: str,
    id_column: str,
    model: BaseModel,
) -> dict[str, Any]:
    values = model.model_dump()
    columns = list(values)
    placeholders = ", ".join("?" for _ in columns)
    column_sql = ", ".join(columns)
    try:
        cursor = connection.execute(
            f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})",
            tuple(_db_value(values[column]) for column in columns),
        )
    except sqlite3.IntegrityError as exc:
        connection.rollback()
        raise HTTPException(
            status_code=409,
            detail="The record conflicts with existing data or references.",
        ) from exc
    row = connection.execute(
        f"SELECT * FROM {table} WHERE {id_column} = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return dict(row)


def update_record(
    connection: sqlite3.Connection,
    table: str,
    id_column: str,
    record_id: int,
    values: dict[str, Any],
    model: Type[BaseModel],
    *,
    immutable_fields: set[str] | None = None,
) -> dict[str, Any]:
    existing = connection.execute(
        f"SELECT * FROM {table} WHERE {id_column} = ?",
        (record_id,),
    ).fetchone()
    if existing is None:
        raise HTTPException(status_code=404, detail="Record not found")
    if not values:
        raise HTTPException(status_code=400, detail="No fields provided for update")

    fields = set(model.model_fields)
    unknown_fields = set(values) - fields
    if unknown_fields:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported fields: {sorted(unknown_fields)}",
        )
    immutable_fields = immutable_fields or set()
    changed_immutable = set(values) & immutable_fields
    if changed_immutable:
        raise HTTPException(
            status_code=400,
            detail=f"Fields cannot be changed: {sorted(changed_immutable)}",
        )

    merged = {field: existing[field] for field in fields if field in existing.keys()}
    merged.update(values)
    model_value = _validated(model, merged)
    record_values = model_value.model_dump()
    updates = {
        field: record_values[field]
        for field in fields - immutable_fields
    }
    assignments = ", ".join(f"{field} = ?" for field in updates)
    if table in {"policies", "claims"}:
        assignments += ", last_updated = CURRENT_TIMESTAMP"
    try:
        connection.execute(
            f"UPDATE {table} SET {assignments} WHERE {id_column} = ?",
            tuple(_db_value(value) for value in updates.values()) + (record_id,),
        )
    except sqlite3.IntegrityError as exc:
        connection.rollback()
        raise HTTPException(
            status_code=409,
            detail="The record conflicts with existing data or references.",
        ) from exc
    row = connection.execute(
        f"SELECT * FROM {table} WHERE {id_column} = ?",
        (record_id,),
    ).fetchone()
    return dict(row)


def delete_record(
    connection: sqlite3.Connection,
    table: str,
    id_column: str,
    record_id: int,
) -> None:
    try:
        cursor = connection.execute(
            f"DELETE FROM {table} WHERE {id_column} = ?",
            (record_id,),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Record not found")
    except sqlite3.IntegrityError as exc:
        connection.rollback()
        raise HTTPException(
            status_code=409,
            detail="This record is referenced by other records and cannot be deleted.",
        ) from exc


def log_activity(
    connection: sqlite3.Connection,
    user: dict[str, Any],
    *,
    event_type: str,
    resource_type: str,
    resource_id: int,
    status_code: int,
) -> None:
    record_activity(
        connection,
        event_type=event_type,
        outcome="SUCCESS",
        actor_user_id=user["user_id"],
        resource_type=resource_type,
        resource_id=resource_id,
        status_code=status_code,
    )
    connection.commit()
