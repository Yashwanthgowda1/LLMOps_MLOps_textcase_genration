# import sqlite3
# import unittest
# from datetime import date, timedelta
# from pathlib import Path

# from fastapi import HTTPException

# from Api_mock.Basemodel import ClaimCreate, ClaimSettlementCreate
# from Api_mock.routers.claims import (
#     create_claim,
#     create_claim_settlement,
#     update_claim,
#     update_claim_settlement,
# )


# class ClaimValidationTests(unittest.TestCase):
#     def setUp(self):
#         self.connection = sqlite3.connect(":memory:")
#         self.connection.row_factory = sqlite3.Row
#         schema_path = Path(__file__).parents[1] / "Sqllite" / "schema.sql"
#         self.connection.executescript(schema_path.read_text(encoding="utf-8"))
#         self._insert_test_data()
#         self.admin = {"user_id": 1, "role": "Admin"}
#         self.agent = {"user_id": 2, "role": "Agent"}

#     def tearDown(self):
#         self.connection.close()

#     def _insert_test_data(self):
#         cursor = self.connection.cursor()
#         cursor.execute(
#             "INSERT INTO users (email, name, password_hash, role) "
#             "VALUES ('admin@example.test', 'Admin', 'hash', 'Admin')"
#         )
#         cursor.execute(
#             "INSERT INTO users (email, name, password_hash, role) "
#             "VALUES ('agent@example.test', 'Agent', 'hash', 'Agent')"
#         )
#         cursor.execute(
#             "INSERT INTO branches (branch_name, region) VALUES ('Test', 'South')"
#         )
#         cursor.execute(
#             """INSERT INTO agents (user_id, first_name, last_name, email, branch_id)
#                VALUES (2, 'Test', 'Agent', 'agent@example.test', 1)"""
#         )
#         cursor.execute(
#             """INSERT INTO customers (first_name, last_name, dob, email)
#                VALUES ('Test', 'Customer', '1990-01-01', 'customer@example.test')"""
#         )
#         cursor.execute(
#             """INSERT INTO insurance_products
#                (product_name, product_code, insurance_type)
#                VALUES ('Test Policy', 'TEST', 'Auto')"""
#         )
#         cursor.execute(
#             """INSERT INTO policies
#                (policy_number, customer_id, product_id, agent_id, start_date,
#                 end_date, sum_assured, annual_premium, status)
#                VALUES ('POLICY-1', 1, 1, 1, ?, ?, 10000, 100, 'Active')""",
#             (
#                 (date.today() - timedelta(days=30)).isoformat(),
#                 (date.today() + timedelta(days=30)).isoformat(),
#             ),
#         )
#         self.connection.commit()

#     def _claim(self, *, amount=500, incident_date=None):
#         incident_date = incident_date or date.today()
#         return ClaimCreate(
#             claim_number=f"CLAIM-{amount}-{incident_date}",
#             policy_id=1,
#             customer_id=1,
#             incident_date=incident_date,
#             claim_date=date.today(),
#             claim_type="Accident",
#             claim_amount=amount,
#         )

#     def test_rejects_negative_claim_amount_and_audits_denial(self):
#         with self.assertRaises(HTTPException) as error:
#             create_claim(self._claim(amount=-500), self.connection, self.admin)

#         self.assertEqual(error.exception.status_code, 400)
#         self.assertEqual(
#             self.connection.execute("SELECT COUNT(*) FROM claims").fetchone()[0],
#             0,
#         )
#         self.assertEqual(
#             self.connection.execute(
#                 "SELECT outcome FROM activity_logs WHERE event_type = 'CLAIM_CREATE'"
#             ).fetchone()["outcome"],
#             "DENIED",
#         )

#     def test_rejects_incident_outside_expired_policy_coverage(self):
#         yesterday = date.today() - timedelta(days=1)
#         self.connection.execute(
#             "UPDATE policies SET end_date = ? WHERE policy_id = 1",
#             (yesterday.isoformat(),),
#         )

#         with self.assertRaises(HTTPException) as error:
#             create_claim(self._claim(), self.connection, self.admin)

#         self.assertEqual(error.exception.status_code, 400)
#         self.assertIn("policy coverage period", error.exception.detail)

#     def test_rejects_future_incident_date(self):
#         with self.assertRaises(HTTPException) as error:
#             create_claim(
#                 self._claim(incident_date=date.today() + timedelta(days=1)),
#                 self.connection,
#                 self.admin,
#             )

#         self.assertEqual(error.exception.status_code, 400)
#         self.assertIn("future", error.exception.detail)

#     def test_settlement_requires_approved_claim_and_admin_settlement_endpoint(self):
#         claim = create_claim(self._claim(), self.connection, self.admin)

#         with self.assertRaises(HTTPException) as agent_error:
#             update_claim(
#                 claim["claim_id"],
#                 {"status": "Settled"},
#                 self.connection,
#                 self.agent,
#             )
#         self.assertEqual(agent_error.exception.status_code, 403)

#         with self.assertRaises(HTTPException) as admin_error:
#             update_claim(
#                 claim["claim_id"],
#                 {"status": "Settled"},
#                 self.connection,
#                 self.admin,
#             )
#         self.assertEqual(admin_error.exception.status_code, 400)

#         settlement_data = ClaimSettlementCreate(
#             claim_id=claim["claim_id"],
#             settled_amount=400,
#             settled_date=date.today(),
#         )
#         with self.assertRaises(HTTPException) as unapproved_error:
#             create_claim_settlement(
#                 claim["claim_id"],
#                 settlement_data,
#                 self.connection,
#                 self.admin,
#             )
#         self.assertEqual(unapproved_error.exception.status_code, 400)

#         update_claim(
#             claim["claim_id"],
#             {"status": "Approved"},
#             self.connection,
#             self.admin,
#         )
#         create_claim_settlement(
#             claim["claim_id"],
#             settlement_data,
#             self.connection,
#             self.admin,
#         )
#         updated_claim = self.connection.execute(
#             "SELECT status FROM claims WHERE claim_id = ?",
#             (claim["claim_id"],),
#         ).fetchone()
#         self.assertEqual(updated_claim["status"], "Settled")

#         settlement_id = self.connection.execute(
#             "SELECT settlement_id FROM claim_settlements WHERE claim_id = ?",
#             (claim["claim_id"],),
#         ).fetchone()["settlement_id"]
#         with self.assertRaises(HTTPException) as update_error:
#             update_claim_settlement(
#                 claim["claim_id"],
#                 settlement_id,
#                 {"settled_amount": 350},
#                 self.connection,
#                 self.admin,
#             )
#         self.assertEqual(update_error.exception.status_code, 400)


# if __name__ == "__main__":
#     unittest.main().


# here need to tets the claim realted and amount transcation related stuff
