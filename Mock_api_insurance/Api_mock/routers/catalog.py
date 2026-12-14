import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from ..Basemodel import (
    InsuranceProductCreate,
    PolicyCreate,
    PolicyCoverageCreate,
)
from ..auth import get_current_user
from .common import (
    accessible_policy_ids,
    create_record,
    delete_record,
    ensure_policy_access,
    get_db,
    log_activity,
    require_roles,
    row_dict,
    update_record,
)

router = APIRouter(tags=["Insurance catalog and policies"])


def _product_row(connection: sqlite3.Connection, product_id: int) -> dict[str, Any]:
    row = connection.execute(
        "SELECT * FROM insurance_products WHERE product_id = ?",
        (product_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Insurance product not found")
    return dict(row)


@router.get("/insurance-products")
def list_insurance_products(
    connection: sqlite3.Connection = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    rows = connection.execute(
        "SELECT * FROM insurance_products ORDER BY product_id"
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/insurance-products/{product_id}")
def get_insurance_product(
    product_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    return _product_row(connection, product_id)


@router.post("/insurance-products", status_code=status.HTTP_201_CREATED)
def create_insurance_product(
    data: InsuranceProductCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    record = create_record(connection, "insurance_products", "product_id", data)
    log_activity(
        connection,
        user,
        event_type="PRODUCT_CREATE",
        resource_type="INSURANCE_PRODUCT",
        resource_id=record["product_id"],
        status_code=201,
    )
    return record


@router.patch("/insurance-products/{product_id}")
def update_insurance_product(
    product_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    record = update_record(
        connection,
        "insurance_products",
        "product_id",
        product_id,
        data,
        InsuranceProductCreate,
    )
    log_activity(
        connection,
        user,
        event_type="PRODUCT_UPDATE",
        resource_type="INSURANCE_PRODUCT",
        resource_id=product_id,
        status_code=200,
    )
    return record


@router.delete(
    "/insurance-products/{product_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_insurance_product(
    product_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    _product_row(connection, product_id)
    delete_record(connection, "insurance_products", "product_id", product_id)
    log_activity(
        connection,
        user,
        event_type="PRODUCT_DELETE",
        resource_type="INSURANCE_PRODUCT",
        resource_id=product_id,
        status_code=204,
    )


@router.get("/policies")
def list_policies(
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    policy_ids = accessible_policy_ids(connection, user)
    if not policy_ids:
        return []
    placeholders = ", ".join("?" for _ in policy_ids)
    rows = connection.execute(
        f"SELECT * FROM policies WHERE policy_id IN ({placeholders}) ORDER BY policy_id",
        policy_ids,
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/policies/{policy_id}")
def get_policy(
    policy_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_policy_access(connection, policy_id, user)
    row = connection.execute(
        "SELECT * FROM policies WHERE policy_id = ?",
        (policy_id,),
    ).fetchone()
    return dict(row)


@router.post("/policies", status_code=status.HTTP_201_CREATED)
def create_policy(
    data: PolicyCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent")
    payload = data.model_dump()
    if user["role"] == "Agent":
        agent = connection.execute(
            "SELECT agent_id FROM agents WHERE user_id = ?",
            (user["user_id"],),
        ).fetchone()
        if agent is None:
            raise HTTPException(status_code=403, detail="Agent profile not found")
        if payload["agent_id"] not in (None, agent["agent_id"]):
            raise HTTPException(status_code=403, detail="Cannot assign another agent")
        payload["agent_id"] = agent["agent_id"]
    record = create_record(
        connection, "policies", "policy_id", PolicyCreate.model_validate(payload)
    )
    log_activity(
        connection,
        user,
        event_type="POLICY_CREATE",
        resource_type="POLICY",
        resource_id=record["policy_id"],
        status_code=201,
    )
    return record


@router.patch("/policies/{policy_id}")
def update_policy(
    policy_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent")
    ensure_policy_access(connection, policy_id, user)
    record = update_record(
        connection,
        "policies",
        "policy_id",
        policy_id,
        data,
        PolicyCreate,
        immutable_fields={"customer_id", "agent_id"},
    )
    log_activity(
        connection,
        user,
        event_type="POLICY_UPDATE",
        resource_type="POLICY",
        resource_id=policy_id,
        status_code=200,
    )
    return record


@router.delete("/policies/{policy_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_policy(
    policy_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin")
    ensure_policy_access(connection, policy_id, user)
    delete_record(connection, "policies", "policy_id", policy_id)
    log_activity(
        connection,
        user,
        event_type="POLICY_DELETE",
        resource_type="POLICY",
        resource_id=policy_id,
        status_code=204,
    )


@router.get("/policies/{policy_id}/coverage")
def list_policy_coverage(
    policy_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ensure_policy_access(connection, policy_id, user)
    rows = connection.execute(
        "SELECT * FROM policy_coverage WHERE policy_id = ? ORDER BY coverage_id",
        (policy_id,),
    ).fetchall()
    return [dict(row) for row in rows]


@router.post(
    "/policies/{policy_id}/coverage",
    status_code=status.HTTP_201_CREATED,
)
def create_policy_coverage(
    policy_id: int,
    data: PolicyCoverageCreate,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Underwriter")
    ensure_policy_access(connection, policy_id, user)
    if data.policy_id != policy_id:
        raise HTTPException(status_code=400, detail="Policy ID does not match URL")
    record = create_record(connection, "policy_coverage", "coverage_id", data)
    log_activity(
        connection,
        user,
        event_type="COVERAGE_CREATE",
        resource_type="POLICY_COVERAGE",
        resource_id=record["coverage_id"],
        status_code=201,
    )
    return record


@router.get("/policy-coverage/{coverage_id}")
def get_policy_coverage(
    coverage_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    row = connection.execute(
        "SELECT * FROM policy_coverage WHERE coverage_id = ?",
        (coverage_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Coverage not found")
    ensure_policy_access(connection, row["policy_id"], user)
    return dict(row)


@router.patch("/policy-coverage/{coverage_id}")
def update_policy_coverage(
    coverage_id: int,
    data: dict[str, Any],
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Agent", "Underwriter")
    current = connection.execute(
        "SELECT policy_id FROM policy_coverage WHERE coverage_id = ?",
        (coverage_id,),
    ).fetchone()
    if current is None:
        raise HTTPException(status_code=404, detail="Coverage not found")
    ensure_policy_access(connection, current["policy_id"], user)
    record = update_record(
        connection,
        "policy_coverage",
        "coverage_id",
        coverage_id,
        data,
        PolicyCoverageCreate,
        immutable_fields={"policy_id"},
    )
    log_activity(
        connection,
        user,
        event_type="COVERAGE_UPDATE",
        resource_type="POLICY_COVERAGE",
        resource_id=coverage_id,
        status_code=200,
    )
    return record


@router.delete(
    "/policy-coverage/{coverage_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_policy_coverage(
    coverage_id: int,
    connection: sqlite3.Connection = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    require_roles(user, "Admin", "Underwriter")
    current = connection.execute(
        "SELECT policy_id FROM policy_coverage WHERE coverage_id = ?",
        (coverage_id,),
    ).fetchone()
    if current is None:
        raise HTTPException(status_code=404, detail="Coverage not found")
    ensure_policy_access(connection, current["policy_id"], user)
    delete_record(connection, "policy_coverage", "coverage_id", coverage_id)
    log_activity(
        connection,
        user,
        event_type="COVERAGE_DELETE",
        resource_type="POLICY_COVERAGE",
        resource_id=coverage_id,
        status_code=204,
    )
