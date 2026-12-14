import sqlite3
from typing import Optional, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..Basemodel import PaymentCreate, PaymentReceiptCreate, PremiumCreate
from ..auth import get_current_user
from .common import (
    accessible_policy_ids,
    create_record,
    delete_record,
    ensure_policy_access,
    get_db,
    log_activity,
    require_roles,
    update_record,
)

router = APIRouter(tags=["Premiums and payments"])


def _policy_for_premium(
    connection: sqlite3.Connection,
    premium_id: int,
) -> int:
    row = connection.execute(
        "SELECT policy_id FROM premiums WHERE premium_id = ?",
        (premium_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Premium not found")
    return row["policy_id"]


def _policy_for_payment(
    connection: sqlite3.Connection,
    payment_id: int,
) -> int:
    row = connection.execute(
        "SELECT policy_id FROM payments WHERE payment_id = ?",
        (payment_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    return row["policy_id"]


def _policy_for_receipt(
    connection: sqlite3.Connection,
    receipt_id: int,
) -> tuple[int, int]:
    row = connection.execute(
        """
        SELECT pr.payment_id, p.policy_id
        FROM payment_receipts pr
        JOIN payments p ON p.payment_id = pr.payment_id
        WHERE pr.receipt_id = ?
        """,
        (receipt_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Payment receipt not found")
    return row["payment_id"], row["policy_id"]


def _list_policy_rows(
    connection: sqlite3.Connection,
    *,
    table: str,
    policy_column: str,
    id_column: str,
    policy_ids: list[int],
    extra_filter: str = "",
    extra_values: tuple[Any, ...] = (),
):
    if not policy_ids:
        return []
    placeholders = ", ".join("?" for _ in policy_ids)
    sql = (
        f"SELECT * FROM {table} WHERE {policy_column} IN ({placeholders})"
        f"{extra_filter} ORDER BY {id_column}"
    )
    rows = connection.execute(
        sql,
        tuple(policy_ids) + extra_values,
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/premiums")
def list_premiums(
    policy_id: Optional[int] = None,
    premium_status: Optional[str] = Query(default=None, alias="status"),
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    policy_ids = accessible_policy_ids(connection, user)
    if policy_id is not None:
        ensure_policy_access(connection, policy_id, user)
        policy_ids = [policy_id] if policy_id in policy_ids else []
    filter_sql = " AND status = ?" if premium_status else ""
    filter_values = (premium_status,) if premium_status else ()
    return _list_policy_rows(
        connection,
        table="premiums",
        policy_column="policy_id",
        id_column="premium_id",
        policy_ids=policy_ids,
        extra_filter=filter_sql,
        extra_values=filter_values,
    )


@router.get("/premiums/{premium_id}")
def get_premium(
    premium_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_policy_access(connection, _policy_for_premium(connection, premium_id), user)
    row = connection.execute(
        "SELECT * FROM premiums WHERE premium_id = ?",
        (premium_id,),
    ).fetchone()
    return dict(row)


@router.post("/premiums", status_code=status.HTTP_201_CREATED)
def create_premium(
    data: PremiumCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Underwriter")
    ensure_policy_access(connection, data.policy_id, user)
    record = create_record(connection, "premiums", "premium_id", data)
    log_activity(
        connection,
        user,
        event_type="PREMIUM_CREATE",
        resource_type="PREMIUM",
        resource_id=record["premium_id"],
        status_code=201,
    )
    return record


@router.patch("/premiums/{premium_id}")
def update_premium(
    premium_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Underwriter")
    ensure_policy_access(connection, _policy_for_premium(connection, premium_id), user)
    record = update_record(
        connection,
        "premiums",
        "premium_id",
        premium_id,
        data,
        PremiumCreate,
        immutable_fields={"policy_id"},
    )
    log_activity(
        connection,
        user,
        event_type="PREMIUM_UPDATE",
        resource_type="PREMIUM",
        resource_id=premium_id,
        status_code=200,
    )
    return record


@router.delete("/premiums/{premium_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_premium(
    premium_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Underwriter")
    ensure_policy_access(connection, _policy_for_premium(connection, premium_id), user)
    delete_record(connection, "premiums", "premium_id", premium_id)
    log_activity(
        connection,
        user,
        event_type="PREMIUM_DELETE",
        resource_type="PREMIUM",
        resource_id=premium_id,
        status_code=204,
    )


@router.get("/payments")
def list_payments(
    policy_id: Optional[int] = None,
    payment_status: Optional[str] = Query(default=None, alias="status"),
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    policy_ids = accessible_policy_ids(connection, user)
    if policy_id is not None:
        ensure_policy_access(connection, policy_id, user)
        policy_ids = [policy_id] if policy_id in policy_ids else []
    filter_sql = " AND status = ?" if payment_status else ""
    filter_values = (payment_status,) if payment_status else ()
    return _list_policy_rows(
        connection,
        table="payments",
        policy_column="policy_id",
        id_column="payment_id",
        policy_ids=policy_ids,
        extra_filter=filter_sql,
        extra_values=filter_values,
    )


@router.get("/payments/failed")
def list_failed_payments(
    policy_id: Optional[int] = None,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    policy_ids = accessible_policy_ids(connection, user)
    if policy_id is not None:
        ensure_policy_access(connection, policy_id, user)
        policy_ids = [policy_id] if policy_id in policy_ids else []
    return _list_policy_rows(
        connection,
        table="payments",
        policy_column="policy_id",
        id_column="payment_id",
        policy_ids=policy_ids,
        extra_filter=" AND status = ?",
        extra_values=("Failed",),
    )


@router.get("/payments/{payment_id}")
def get_payment(
    payment_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_policy_access(connection, _policy_for_payment(connection, payment_id), user)
    row = connection.execute(
        "SELECT * FROM payments WHERE payment_id = ?",
        (payment_id,),
    ).fetchone()
    return dict(row)


@router.post("/payments", status_code=status.HTTP_201_CREATED)
def create_payment(
    data: PaymentCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Customer")
    ensure_policy_access(connection, data.policy_id, user)
    if data.premium_id is not None:
        premium = connection.execute(
            "SELECT policy_id FROM premiums WHERE premium_id = ?",
            (data.premium_id,),
        ).fetchone()
        if premium is None or premium["policy_id"] != data.policy_id:
            raise HTTPException(
                status_code=400,
                detail="Premium does not belong to the supplied policy",
            )
    record = create_record(connection, "payments", "payment_id", data)
    log_activity(
        connection,
        user,
        event_type="PAYMENT_CREATE",
        resource_type="PAYMENT",
        resource_id=record["payment_id"],
        status_code=201,
    )
    return record


@router.patch("/payments/{payment_id}")
def update_payment(
    payment_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent")
    ensure_policy_access(connection, _policy_for_payment(connection, payment_id), user)
    record = update_record(
        connection,
        "payments",
        "payment_id",
        payment_id,
        data,
        PaymentCreate,
        immutable_fields={"policy_id", "premium_id"},
    )
    log_activity(
        connection,
        user,
        event_type="PAYMENT_UPDATE",
        resource_type="PAYMENT",
        resource_id=payment_id,
        status_code=200,
    )
    return record


@router.delete("/payments/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_payment(
    payment_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    ensure_policy_access(connection, _policy_for_payment(connection, payment_id), user)
    delete_record(connection, "payments", "payment_id", payment_id)
    log_activity(
        connection,
        user,
        event_type="PAYMENT_DELETE",
        resource_type="PAYMENT",
        resource_id=payment_id,
        status_code=204,
    )


@router.get("/payments/{payment_id}/receipts")
def list_payment_receipts(
    payment_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_policy_access(connection, _policy_for_payment(connection, payment_id), user)
    rows = connection.execute(
        """
        SELECT * FROM payment_receipts
        WHERE payment_id = ?
        ORDER BY receipt_id
        """,
        (payment_id,),
    ).fetchall()
    return [dict(row) for row in rows]


@router.post(
    "/payments/{payment_id}/receipts",
    status_code=status.HTTP_201_CREATED,
)
def create_payment_receipt(
    payment_id: int,
    data: PaymentReceiptCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent")
    ensure_policy_access(connection, _policy_for_payment(connection, payment_id), user)
    if data.payment_id != payment_id:
        raise HTTPException(status_code=400, detail="Payment ID does not match URL")
    record = create_record(connection, "payment_receipts", "receipt_id", data)
    log_activity(
        connection,
        user,
        event_type="PAYMENT_RECEIPT_CREATE",
        resource_type="PAYMENT_RECEIPT",
        resource_id=record["receipt_id"],
        status_code=201,
    )
    return record


@router.get("/payment-receipts/{receipt_id}")
def get_payment_receipt(
    receipt_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    receipt = connection.execute(
        "SELECT * FROM payment_receipts WHERE receipt_id = ?",
        (receipt_id,),
    ).fetchone()
    if receipt is None:
        raise HTTPException(status_code=404, detail="Payment receipt not found")
    ensure_policy_access(
        connection, _policy_for_payment(connection, receipt["payment_id"]), user
    )
    return dict(receipt)


@router.patch("/payment-receipts/{receipt_id}")
def update_payment_receipt(
    receipt_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent")
    payment_id, policy_id = _policy_for_receipt(connection, receipt_id)
    ensure_policy_access(connection, policy_id, user)
    record = update_record(
        connection,
        "payment_receipts",
        "receipt_id",
        receipt_id,
        data,
        PaymentReceiptCreate,
        immutable_fields={"payment_id"},
    )
    log_activity(
        connection,
        user,
        event_type="PAYMENT_RECEIPT_UPDATE",
        resource_type="PAYMENT_RECEIPT",
        resource_id=receipt_id,
        status_code=200,
    )
    return record


@router.delete(
    "/payment-receipts/{receipt_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_payment_receipt(
    receipt_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    _, policy_id = _policy_for_receipt(connection, receipt_id)
    ensure_policy_access(connection, policy_id, user)
    delete_record(connection, "payment_receipts", "receipt_id", receipt_id)
    log_activity(
        connection,
        user,
        event_type="PAYMENT_RECEIPT_DELETE",
        resource_type="PAYMENT_RECEIPT",
        resource_id=receipt_id,
        status_code=204,
    )
