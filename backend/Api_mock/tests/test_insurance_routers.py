import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

import backend.Api_mock.database as database
from backend.Api_mock.Mock_api import app
from backend.Api_mock.auth import get_current_user


ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = ROOT / "Mock_api_insurance" / "Sqllite" / "schema.sql"


class InsuranceRouterTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "insurance-test.db"
        connection = sqlite3.connect(self.database_path)
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        connection.execute(
            """INSERT INTO users (email, name, password_hash, role)
               VALUES (?, ?, ?, ?)""",
            ("admin@example.test", "Test Admin", "not-used", "Admin"),
        )
        self.admin_id = connection.execute(
            "SELECT user_id FROM users WHERE email = ?",
            ("admin@example.test",),
        ).fetchone()[0]
        connection.execute(
            """INSERT INTO users (email, name, password_hash, role)
               VALUES (?, ?, ?, ?)""",
            ("customer@example.test", "Test Customer", "not-used", "Customer"),
        )
        self.customer_user_id = connection.execute(
            "SELECT user_id FROM users WHERE email = ?",
            ("customer@example.test",),
        ).fetchone()[0]
        connection.execute(
            """INSERT INTO customers (user_id, first_name, last_name, dob, email)
               VALUES (?, ?, ?, ?, ?)""",
            (
                self.customer_user_id,
                "Test",
                "Customer",
                "1990-01-01",
                "customer@example.test",
            ),
        )
        self.customer_id = connection.execute(
            "SELECT customer_id FROM customers WHERE user_id = ?",
            (self.customer_user_id,),
        ).fetchone()[0]
        connection.execute(
            """INSERT INTO users (email, name, password_hash, role)
               VALUES (?, ?, ?, ?)""",
            ("other@example.test", "Other Customer", "not-used", "Customer"),
        )
        other_user_id = connection.execute(
            "SELECT user_id FROM users WHERE email = ?",
            ("other@example.test",),
        ).fetchone()[0]
        connection.execute(
            """INSERT INTO customers (user_id, first_name, last_name, dob, email)
               VALUES (?, ?, ?, ?, ?)""",
            (other_user_id, "Other", "Customer", "1992-02-02", "other@example.test"),
        )
        self.other_customer_id = connection.execute(
            "SELECT customer_id FROM customers WHERE user_id = ?",
            (other_user_id,),
        ).fetchone()[0]
        connection.commit()
        connection.close()

        self.original_database_path = database.DATABASE_PATH
        database.DATABASE_PATH = self.database_path
        self.original_overrides = app.dependency_overrides.copy()
        self.current_user = {"user_id": self.admin_id, "role": "Admin"}
        app.dependency_overrides[get_current_user] = lambda: self.current_user
        self.client = TestClient(app)

        product = self.client.post(
            "/insurance-products",
            json={
                "product_name": "Test Health",
                "product_code": "TEST-HEALTH",
                "insurance_type": "Health",
                "min_premium": 1000,
            },
        )
        self.assertEqual(product.status_code, 201, product.text)
        self.product_id = product.json()["product_id"]
        self.policy_id = self._create_policy("TEST-POLICY-1", self.customer_id)
        self.other_policy_id = self._create_policy(
            "TEST-POLICY-2", self.other_customer_id
        )

    def tearDown(self):
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.original_overrides)
        database.DATABASE_PATH = self.original_database_path
        self.client.close()
        self.temp_dir.cleanup()

    def _create_policy(self, policy_number, customer_id):
        response = self.client.post(
            "/policies",
            json={
                "policy_number": policy_number,
                "customer_id": customer_id,
                "product_id": self.product_id,
                "start_date": "2026-01-01",
                "end_date": "2027-01-01",
                "sum_assured": 100000,
                "annual_premium": 1200,
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["policy_id"]

    def _use_customer(self):
        self.current_user = {
            "user_id": self.customer_user_id,
            "role": "Customer",
        }

    def test_customer_access_is_limited_to_owned_policies_and_claims(self):
        self._use_customer()

        policy_ids = {
            row["policy_id"] for row in self.client.get("/policies").json()
        }
        self.assertEqual(policy_ids, {self.policy_id})
        self.assertEqual(
            self.client.get(f"/policies/{self.other_policy_id}").status_code,
            403,
        )

        claim = self.client.post(
            "/claims",
            json={
                "claim_number": "TEST-CLAIM-1",
                "policy_id": self.policy_id,
                "customer_id": self.customer_id,
                "incident_date": "2026-02-01",
                "claim_date": "2026-02-02",
                "claim_type": "Health",
                "claim_amount": 500,
            },
        )
        self.assertEqual(claim.status_code, 201, claim.text)
        self.assertIn(
            "CLAIM_SUBMITTED",
            {
                event["event_type"]
                for event in self.client.get(
                    f"/claims/{claim.json()['claim_id']}/history"
                ).json()["events"]
            },
        )

    def test_failed_payment_filter_and_payment_receipts(self):
        self._use_customer()
        payment = self.client.post(
            "/payments",
            json={
                "policy_id": self.policy_id,
                "amount_paid": 1200,
                "payment_date": "2026-01-01T10:00:00",
                "payment_mode": "UPI",
                "status": "Failed",
            },
        )
        self.assertEqual(payment.status_code, 201, payment.text)
        payment_id = payment.json()["payment_id"]

        self.assertEqual(
            [row["payment_id"] for row in self.client.get("/payments/failed").json()],
            [payment_id],
        )
        self.assertEqual(
            [row["payment_id"] for row in self.client.get(
                "/payments?status=Failed"
            ).json()],
            [payment_id],
        )

        self.current_user = {"user_id": self.admin_id, "role": "Admin"}
        receipt = self.client.post(
            f"/payments/{payment_id}/receipts",
            json={
                "payment_id": payment_id,
                "receipt_number": "TEST-RECEIPT-1",
                "issued_date": "2026-01-01",
            },
        )
        self.assertEqual(receipt.status_code, 201, receipt.text)
        self.assertEqual(
            len(self.client.get(f"/payments/{payment_id}/receipts").json()),
            1,
        )

    def test_customer_cannot_create_products_or_access_other_customer_risk(self):
        self._use_customer()
        denied = self.client.post(
            "/insurance-products",
            json={
                "product_name": "Forbidden",
                "product_code": "FORBIDDEN",
                "insurance_type": "Health",
            },
        )
        self.assertEqual(denied.status_code, 403)

        self.current_user = {"user_id": self.admin_id, "role": "Admin"}
        risk = self.client.post(
            "/risk-profiles",
            json={"customer_id": self.other_customer_id, "risk_category": "Low"},
        )
        self.assertEqual(risk.status_code, 201, risk.text)
        self._use_customer()
        self.assertEqual(
            self.client.get(f"/risk-profiles/{risk.json()['risk_id']}").status_code,
            403,
        )

    def test_health_and_vehicle_details_are_available_from_policy_data(self):
        self._use_customer()
        claim = self.client.post(
            "/claims",
            json={
                "claim_number": "TEST-CLAIM-DETAILS",
                "policy_id": self.policy_id,
                "customer_id": self.customer_id,
                "incident_date": "2026-02-01",
                "claim_date": "2026-02-02",
                "claim_type": "Health",
                "claim_amount": 500,
            },
        )
        self.assertEqual(claim.status_code, 201, claim.text)
        claim_id = claim.json()["claim_id"]

        member = self.client.post(
            "/health-members",
            json={
                "policy_id": self.policy_id,
                "full_name": "Test Member",
                "relationship": "Self",
            },
        )
        self.assertEqual(member.status_code, 201, member.text)
        vehicle = self.client.post(
            "/vehicles",
            json={
                "policy_id": self.policy_id,
                "make": "Test",
                "model": "Vehicle",
            },
        )
        self.assertEqual(vehicle.status_code, 201, vehicle.text)
        self.assertEqual(
            len(self.client.get(f"/claims/{claim_id}/health-details").json()),
            1,
        )
        self.assertEqual(
            len(self.client.get(f"/claims/{claim_id}/vehicle-details").json()),
            1,
        )


if __name__ == "__main__":
    unittest.main()
