
from typing import Any
from urllib.parse import urljoin

import httpx

import os
from pathlib import Path

from dotenv import load_dotenv

class APIClient:
    """Generic HTTP client driven by platform configuration."""

    def __init__(self, platform_config: dict[str, Any]):
        self.config = platform_config

        self.base_url = self.config["platform"]["base_url"]
        self.headers = self.config["defaults"].get("headers", {}).copy()

        # Load environment variables from the project root.
        project_root = Path(__file__).resolve().parents[2]
        load_dotenv(dotenv_path=project_root / ".env")

        # Apply API-key authentication when configured.
        auth = self.config.get("authentication", {})

        if auth.get("type") == "api_key":
            env_name = auth["key_env"]
            header_name = auth["header"]
            api_key = os.getenv(env_name)

            if not api_key:
                raise RuntimeError(
                    f"Missing required environment variable: {env_name}"
                )

            self.headers[header_name] = api_key
        for header_name, header_value in list(self.headers.items()):
            if isinstance(header_value, str) and header_value.startswith("{{") and header_value.endswith("}}"):
                env_name = header_value[2:-2]
                self.headers[header_name] = os.getenv(env_name, header_value)
        self.timeout = 30.0

    def request(
        self,
        endpoint_name: str,
        path_parameters: dict[str, str] | None = None,
        query_parameters: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None
    ) -> Any:
        endpoints = self.config["endpoints"]

        if endpoint_name not in endpoints:
            raise ValueError(
                f"Unknown endpoint: {endpoint_name}"
            )

        endpoint = endpoints[endpoint_name]

        method = endpoint.get("method", "GET").upper()
        path = endpoint["path"]

        # Replace URL path placeholders.
        if path_parameters:
            path = path.format(**path_parameters)

        url = f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"

        # Start with configured query parameters.
        params = endpoint.get("query", {}).copy()

        # Apply runtime query parameters.
        if query_parameters:
            params.update(query_parameters)

        # Remove unresolved placeholders.
        resolved_params = {}

        for key, value in params.items():
            if isinstance(value, str) and value.startswith("{") and value.endswith("}"):
                parameter_name = value[1:-1]

                if query_parameters and parameter_name in query_parameters:
                    resolved_params[key] = query_parameters[parameter_name]
            else:
                resolved_params[key] = value

        params = resolved_params
        # Start with the JSON body defined in the endpoint config.
        request_body = endpoint.get("json", {}).copy()

        # Apply runtime JSON body parameters.
        if json_body:
            request_body.update(json_body)
        with httpx.Client(
            headers=self.headers,
            timeout=self.timeout,
            follow_redirects=True
        ) as client:

            response = client.request(
                method=method,
                url=url,
                params=params,
                json=request_body if request_body else None
            )
            response.raise_for_status()

            return response.json()

