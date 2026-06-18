from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


ApiTransport = Callable[[str, dict[str, str]], dict[str, Any]]


@dataclass(frozen=True)
class ApiConfig:
    base_url: str
    api_key: str


class InvestmentApiClient:
    def __init__(
        self,
        config: ApiConfig,
        transport: ApiTransport | None = None,
    ) -> None:
        self.config = config
        self._transport = transport or self._requests_transport

    def fetch_activity(self, portfolio_id: str) -> list[dict[str, Any]]:
        url = f"{self.config.base_url.rstrip('/')}/portfolios/{portfolio_id}/activity"
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }
        payload = self._transport(url, headers)
        data = payload.get("data", [])
        if not isinstance(data, list):
            raise ValueError("API response field 'data' must be a list")
        return data

    @staticmethod
    def _requests_transport(url: str, headers: dict[str, str]) -> dict[str, Any]:
        import requests

        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("API response must be a JSON object")
        return payload
