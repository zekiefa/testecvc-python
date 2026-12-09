"""Clientes HTTP do protótipo — tudo contra o backend real, nada mockado.

Dois contratos, como o PRD descreve:

- **Broker v1** (`http://localhost:8081`, API key `read-key-dev`): catálogo,
  busca com preço e cotação. É o contrato de catálogo que existe de verdade.
- **Serviço v2** (`http://localhost:8080`, `X-Api-Key` da agência): tenant,
  holds, reservas e faturas.

A visão "Usuário" usa o mesmo catálogo v1; a visão "Agência" usa o v2 para
reservar. A separação é de UI e de papel, não de contrato.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import requests


class ApiError(Exception):
    """Erro do backend, já no formato problem+json (RFC 7807)."""

    def __init__(self, status: int, problem: dict | None, fallback: str):
        self.status = status
        self.problem = problem or {}
        self.type = self.problem.get("type", "about:blank")
        self.title = self.problem.get("title", fallback)
        self.detail = self.problem.get("detail", fallback)
        self.trace_id = self.problem.get("traceId")
        super().__init__(f"{status} {self.title}: {self.detail}")


def _request(base_url: str, api_key: str | None, method: str, path: str,
             timeout: float = 10.0, **kwargs):
    url = f"{base_url.rstrip('/')}{path}"
    headers = {"Accept": "application/json"}
    if api_key:
        headers["X-Api-Key"] = api_key
    try:
        response = requests.request(method, url, headers=headers, timeout=timeout, **kwargs)
    except requests.RequestException as exc:
        raise ApiError(503, None, f"backend indisponível: {exc}") from exc

    if response.status_code >= 400:
        problem = None
        if "problem+json" in response.headers.get("Content-Type", ""):
            try:
                problem = response.json()
            except ValueError:
                problem = None
        raise ApiError(response.status_code, problem, response.text[:200])

    if response.status_code == 204 or not response.content:
        return None
    return response.json()


@dataclass
class BrokerClient:
    """Contrato v1 do broker: catálogo, busca e cotação."""

    base_url: str = "http://localhost:8081"
    api_key: str = "admin-key-dev"
    timeout: float = 10.0

    @classmethod
    def from_env(cls) -> "BrokerClient":
        return cls(
            base_url=os.environ.get("BROKER_BASE_URL", "http://localhost:8081"),
            api_key=os.environ.get("BROKER_API_KEY", "admin-key-dev"),
        )

    def search(self, city: str, checkin: str, checkout: str, adults: int, children: int):
        return _request(self.base_url, self.api_key, "GET", "/v1/search",
                        timeout=self.timeout,
                        params={"cityCode": city, "checkIn": checkin, "checkOut": checkout,
                                "adults": adults, "children": children})

    def hotel(self, hotel_id: int):
        return _request(self.base_url, self.api_key, "GET", f"/v1/hotels/{hotel_id}",
                        timeout=self.timeout)

    def quote(self, hotel_id: int, room_id: int, rate_plan_id: int, checkin: str,
              checkout: str, adults: int, children: int):
        return _request(self.base_url, self.api_key, "POST", "/v1/quotes",
                        timeout=self.timeout,
                        json={"hotelId": hotel_id, "roomId": room_id, "ratePlanId": rate_plan_id,
                              "checkIn": checkin, "checkOut": checkout,
                              "adults": adults, "children": children})

    def bookings(self, checkin: str | None = None, checkout: str | None = None) -> list:
        params = {}
        if checkin:
            params["checkIn"] = checkin
        if checkout:
            params["checkOut"] = checkout
        return _request(self.base_url, self.api_key, "GET", "/v2/bookings",
                        timeout=self.timeout, params=params or None) or []

    def availability(self, room_id: int, checkin: str, checkout: str):
        return _request(self.base_url, self.api_key, "GET", "/v1/availability",
                        timeout=self.timeout,
                        params={"roomTypeId": room_id, "checkIn": checkin, "checkOut": checkout})


@dataclass
class ApiClient:
    """Serviço de reservas v2: tenant, holds, reservas e faturas."""

    base_url: str = "http://localhost:8080"
    api_key: str | None = None
    timeout: float = 10.0

    @classmethod
    def from_env(cls) -> "ApiClient":
        return cls(
            base_url=os.environ.get("API_BASE_URL", "http://localhost:8080"),
            api_key=os.environ.get("API_KEY"),
        )

    def create_tenant(self, name: str) -> dict:
        return _request(self.base_url, None, "POST", "/v2/tenants", timeout=self.timeout,
                        json={"name": name})

    def hold(self, api_client_id: str, room_type_id: int, rate_plan_id: int, checkin: str,
             checkout: str, allotment: int = 1) -> dict:
        # o serviço repassa este body ao broker v2 (DTO HoldRequest)
        return _request(self.base_url, self.api_key, "POST", "/v2/holds", timeout=self.timeout,
                        json={"apiClientId": api_client_id, "roomTypeId": room_type_id,
                              "ratePlanId": rate_plan_id, "checkIn": checkin,
                              "checkOut": checkout, "allotmentPerNight": allotment})

    def confirm_hold(self, hold_id: str) -> dict:
        return _request(self.base_url, self.api_key, "POST",
                        f"/v2/holds/{hold_id}/confirm", timeout=self.timeout)

    def bookings(self, status: str | None = None) -> list:
        params = {"status": status} if status else None
        return _request(self.base_url, self.api_key, "GET", "/v2/bookings",
                        timeout=self.timeout, params=params) or []

    def cancel_booking(self, booking_id: str, tenant_id: str) -> dict:
        return _request(self.base_url, self.api_key, "DELETE",
                        f"/v2/bookings/{booking_id}/cancel", timeout=self.timeout,
                        params={"tenantId": tenant_id})

    def invoices(self, month: str | None = None) -> list:
        params = {"month": month} if month else None
        return _request(self.base_url, self.api_key, "GET", "/v2/invoices",
                        timeout=self.timeout, params=params) or []
