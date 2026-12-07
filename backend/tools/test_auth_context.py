import os
import unittest
from unittest.mock import patch

from backend.tools.customer_tools import get_customer
from backend.tools.http_client import api_request_json


class ToolAuthContextTests(unittest.TestCase):
    def test_login_request_does_not_require_auth_config(self):
        credentials = {"username": "admin@example.test", "password": "test-password"}
        with (
            patch.dict(os.environ, {"BASEURL": "http://insurance.test"}),
            patch("backend.tools.http_client.requests.request") as request,
        ):
            request.return_value.json.return_value = {"access_token": "test-token"}

            result = api_request_json("POST", "/login", data=credentials)

        self.assertEqual(result, {"access_token": "test-token"})
        self.assertEqual(request.call_args.kwargs["data"], credentials)
        self.assertNotIn("Authorization", request.call_args.kwargs["headers"])

    def test_customer_tool_uses_configured_token_without_exposing_it(self):
        with (
            patch.dict(os.environ, {"BASEURL": "http://insurance.test"}),
            patch("backend.tools.http_client.requests.request") as request,
        ):
            request.return_value.json.return_value = {"customer_id": 615}

            result = get_customer.invoke(
                {"customer_id": 615},
                config={"configurable": {"customer_token": "session-token"}},
            )

        self.assertEqual(result, {"customer_id": 615})
        self.assertNotIn("access_token", get_customer.args)
        self.assertEqual(
            request.call_args.kwargs["headers"]["Authorization"],
            "Bearer session-token",
        )

    def test_authenticated_request_without_configured_token_fails(self):
        with self.assertRaisesRegex(RuntimeError, "configured access token"):
            api_request_json("GET", "/customers/615", config={"configurable": {}})


if __name__ == "__main__":
    unittest.main()
