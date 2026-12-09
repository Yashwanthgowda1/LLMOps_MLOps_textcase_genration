
import os
from typing import Any

import requests
from dotenv import load_dotenv
from langchain_core.runnables import RunnableConfig

load_dotenv()

REQUEST_TIMEOUT_SECONDS = 10


def _access_token_from_config(config: RunnableConfig | None) -> str | None:
    if config is None:
        return None

    configurable = config.get("configurable", {})
    access_token = configurable.get("customer_token")
    if not isinstance(access_token, str) or not access_token.strip():
        raise RuntimeError("Authenticated tool calls require a configured access token")
    return access_token.strip()


def get_base_url() -> str:
    base_url = os.getenv("BASE_URL_API")

    if not base_url:
        raise RuntimeError("BASEURL environment variable is required")

    return base_url.rstrip("/")


def api_request(
    method: str,
    path: str,
    config: RunnableConfig | None = None,
    **kwargs: Any,
) -> requests.Response:
    headers = dict(kwargs.pop("headers", {}))
    access_token = _access_token_from_config(config)
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    response = requests.request(
        method=method,
        url=f"{get_base_url()}{path}",
        headers=headers,
        timeout=REQUEST_TIMEOUT_SECONDS,
        **kwargs,
    )

    response.raise_for_status()

    return response


def api_request_json(
    method: str,
    path: str,
    config: RunnableConfig | None = None,
    **kwargs: Any,
) -> Any:
    response = api_request(
        method=method,
        path=path,
        config=config,
        **kwargs,
    )

    return response.json()


def verify_backend_url() -> str:
    response = requests.get(
        f"{get_base_url()}/openapi.json",
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    response.raise_for_status()

    return "Backend API is reachable."
