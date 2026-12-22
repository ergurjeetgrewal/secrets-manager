from __future__ import annotations

from typing import Any

import httpx


class ApiError(Exception):
    """Raised when the API returns a Prosbro envelope with status >= 400."""

    def __init__(self, status: int, message: str, data: Any = None) -> None:
        super().__init__(f"{status}: {message}")
        self.status = status
        self.message = message
        self.data = data


def _param_path(name: str) -> str:
    """Normalize parameter name to the API path segment (leading slash required in store)."""
    return name if name.startswith("/") else f"/{name}"


class Client:
    """Native secrets-manager HTTP client (Bearer token + Prosbro envelope)."""

    def __init__(
        self,
        *,
        base_url: str,
        token: str,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self._base_url,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=timeout,
            transport=transport,
        )
        self.secrets = SecretsAPI(self)
        self.parameters = ParametersAPI(self)
        self.firms = FirmsAPI(self)

    def close(self) -> None:
        # httpx ASGITransport (used in tests) only exposes aclose(); tolerate that.
        transport = getattr(self._client, "_transport", None)
        if transport is not None and not hasattr(transport, "close"):
            return
        self._client.close()

    def __enter__(self) -> Client:
        return self

    def __exit__(self, *_) -> None:
        self.close()

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        resp = self._client.request(method, path, **kwargs)
        try:
            body = resp.json()
        except Exception as exc:  # noqa: BLE001
            raise ApiError(resp.status_code, resp.text or "Non-JSON response") from exc
        if not isinstance(body, dict) or "status" not in body:
            raise ApiError(resp.status_code, "Response missing Prosbro envelope", body)
        status = int(body.get("status", resp.status_code))
        message = str(body.get("message", ""))
        data = body.get("data")
        if status >= 400 or resp.status_code >= 400:
            raise ApiError(status, message or resp.reason_phrase, data)
        return data

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    def ready(self) -> dict[str, Any]:
        return self._request("GET", "/health/ready")


class FirmsAPI:
    def __init__(self, client: Client) -> None:
        self._c = client

    def me(self) -> dict[str, Any]:
        return self._c._request("GET", "/api/v1/firms/me")


class SecretsAPI:
    def __init__(self, client: Client) -> None:
        self._c = client

    def create(self, name: str, secret_string: str, description: str | None = None) -> dict:
        return self._c._request(
            "POST",
            "/api/v1/secrets",
            json={"name": name, "secret_string": secret_string, "description": description},
        )

    def describe(self, name: str) -> dict:
        return self._c._request("GET", f"/api/v1/secrets/{name}")

    def get(
        self,
        name: str,
        *,
        stage: str | None = None,
        version: int | None = None,
    ) -> str:
        params: dict[str, Any] = {"with_value": True}
        if stage:
            params["stage"] = stage
        if version is not None:
            params["version"] = version
        data = self._c._request("GET", f"/api/v1/secrets/{name}", params=params)
        return data["secret_string"]

    def put(self, name: str, secret_string: str, *, promote_to_current: bool = True) -> dict:
        return self._c._request(
            "PUT",
            f"/api/v1/secrets/{name}",
            json={"secret_string": secret_string, "promote_to_current": promote_to_current},
        )

    def list(self) -> list[dict]:
        return self._c._request("GET", "/api/v1/secrets")

    def delete(self, name: str) -> None:
        self._c._request("DELETE", f"/api/v1/secrets/{name}")


class ParametersAPI:
    def __init__(self, client: Client) -> None:
        self._c = client

    def put(
        self,
        name: str,
        value: str,
        *,
        type: str = "STRING",
        overwrite: bool = False,
        description: str | None = None,
    ) -> dict:
        return self._c._request(
            "PUT",
            "/api/v1/parameters",
            json={
                "name": _param_path(name),
                "value": value,
                "type": type,
                "overwrite": overwrite,
                "description": description,
            },
        )

    def get(self, name: str, *, decrypt: bool = False) -> str | None:
        path = _param_path(name)
        data = self._c._request(
            "GET",
            f"/api/v1/parameters{path}",
            params={"with_decryption": decrypt},
        )
        return data.get("value")

    def list(self, path: str | None = None, *, recursive: bool = True) -> list[dict]:
        params: dict[str, Any] = {"recursive": recursive}
        if path:
            params["path"] = path
        return self._c._request("GET", "/api/v1/parameters", params=params)

    def delete(self, name: str) -> None:
        path = _param_path(name)
        self._c._request("DELETE", f"/api/v1/parameters{path}")
