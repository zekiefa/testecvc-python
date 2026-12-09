"""Testes do cliente HTTP: erros e chamadas, sem tocar no backend real."""
from unittest.mock import MagicMock, patch

import pytest
import requests

from client import ApiClient, ApiError, BrokerClient


def _response(status=200, json_data=None, headers=None, text=""):
    response = MagicMock()
    response.status_code = status
    response.headers = headers or {"Content-Type": "application/json"}
    response.content = b"{}" if json_data is not None else b""
    response.json.return_value = json_data or {}
    response.text = text
    return response


class TestApiError:
    def test_problem_json_fields_are_exposed(self):
        exc = ApiError(409, {"type": "urn:conflict", "title": "Conflict",
                             "detail": "sem estoque", "traceId": "abc"}, "fallback")
        assert exc.status == 409
        assert exc.type == "urn:conflict"
        assert exc.title == "Conflict"
        assert exc.detail == "sem estoque"
        assert exc.trace_id == "abc"

    def test_missing_problem_uses_fallback(self):
        exc = ApiError(503, None, "API indisponível")
        assert exc.type == "about:blank"
        assert exc.detail == "API indisponível"


class TestBrokerClient:
    def test_search_calls_v1_search(self):
        with patch("client.requests.request") as req:
            req.return_value = _response(json_data={"hotels": []})
            result = BrokerClient().search("serra-negra", "2027-04-10", "2027-04-13", 1, 0)
        assert result == {"hotels": []}
        args, kwargs = req.call_args
        assert args[1].endswith("/v1/search")
        assert kwargs["params"]["cityCode"] == "serra-negra"

    def test_quote_posts_v1_quotes(self):
        with patch("client.requests.request") as req:
            req.return_value = _response(json_data={"totalAmount": 100})
            BrokerClient().quote(1, 2, 3, "2027-04-10", "2027-04-13", 1, 0)
        args, kwargs = req.call_args
        assert args[1].endswith("/v1/quotes")
        assert kwargs["json"]["roomId"] == 2

    def test_backend_down_raises_api_error(self):
        with patch("client.requests.request", side_effect=requests.ConnectionError("down")):
            with pytest.raises(ApiError) as info:
                BrokerClient().search("x", "2027-04-10", "2027-04-13", 1, 0)
        assert info.value.status == 503


class TestApiClient:
    def test_create_tenant_does_not_send_key(self):
        with patch("client.requests.request") as req:
            req.return_value = _response(status=201, json_data={"apiKey": "k"})
            data = ApiClient(api_key="anterior").create_tenant("Agência")
        assert data == {"apiKey": "k"}
        _, kwargs = req.call_args
        assert "X-Api-Key" not in kwargs["headers"]

    def test_bookings_sends_api_key(self):
        with patch("client.requests.request") as req:
            req.return_value = _response(json_data=[])
            ApiClient(api_key="k").bookings()
        _, kwargs = req.call_args
        assert kwargs["headers"]["X-Api-Key"] == "k"

    def test_problem_json_becomes_api_error(self):
        with patch("client.requests.request") as req:
            req.return_value = _response(
                status=404,
                headers={"Content-Type": "application/problem+json"},
                json_data={"type": "urn:not-found", "detail": "reserva de terceiro"},
            )
            with pytest.raises(ApiError) as info:
                ApiClient(api_key="k").cancel_booking("id", "tenant")
        assert info.value.status == 404
        assert info.value.type == "urn:not-found"
