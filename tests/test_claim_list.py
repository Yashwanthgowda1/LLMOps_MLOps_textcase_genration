import sqlite3
import unittest

from Api_mock.routers.claims import list_claims


class ClaimListTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            CREATE TABLE policies (
                policy_id INTEGER PRIMARY KEY,
                agent_id INTEGER,
                customer_id INTEGER
            );
            CREATE TABLE agents (
                agent_id INTEGER PRIMARY KEY,
                user_id INTEGER
            );
            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY,
                user_id INTEGER
            );
            CREATE TABLE claims (
                claim_id INTEGER PRIMARY KEY,
                policy_id INTEGER,
                status TEXT
            );
            """
        )
        self.connection.executemany(
            "INSERT INTO policies (policy_id, agent_id, customer_id) VALUES (?, ?, ?)",
            ((policy_id, 11, 21) for policy_id in range(1, 1000))
        )
        self.connection.execute(
            "INSERT INTO policies (policy_id, agent_id, customer_id) VALUES (1000, 12, 22)"
        )
        self.connection.executemany(
            "INSERT INTO claims (claim_id, policy_id, status) VALUES (?, ?, ?)",
            ((1, 1, "Submitted"), (2, 1000, "Approved")),
        )
        self.connection.executemany(
            "INSERT INTO agents (agent_id, user_id) VALUES (?, ?)",
            ((11, 7), (12, 8)),
        )
        self.connection.executemany(
            "INSERT INTO customers (customer_id, user_id) VALUES (?, ?)",
            ((21, 17), (22, 18)),
        )

    def tearDown(self):
        self.connection.close()

    def test_admin_can_list_claims_without_large_policy_id_parameter_list(self):
        claims = list_claims(
            claim_status=None,
            connection=self.connection,
            user={"user_id": 1, "role": "Admin"},
        )

        self.assertEqual([claim["claim_id"] for claim in claims], [1, 2])

    def test_agent_sees_only_claims_for_assigned_policies(self):
        claims = list_claims(
            claim_status=None,
            connection=self.connection,
            user={"user_id": 7, "role": "Agent"},
        )

        self.assertEqual([claim["claim_id"] for claim in claims], [1])

    def test_customer_sees_only_claims_for_owned_policies(self):
        claims = list_claims(
            claim_status=None,
            connection=self.connection,
            user={"user_id": 18, "role": "Customer"},
        )

        self.assertEqual([claim["claim_id"] for claim in claims], [2])


if __name__ == "__main__":
    unittest.main()
