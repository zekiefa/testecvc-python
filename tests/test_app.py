"""Testes das rotas Flask com os clientes HTTP mockados (sem backend)."""
from unittest.mock import patch

import pytest

import app as app_module
from client import ApiError


@pytest.fixture()
def client():
    app_module.app.config.update(TESTING=True, SECRET_KEY="test")
    return app_module.app.test_client()


def test_home_lists_both_views(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"/agencia" in response.data
    assert b"/usuario" in response.data


def test_agencia_home_shows_forms(client):
    response = client.get("/agencia")
    assert response.status_code == 200
    assert b"Criar ag" in response.data


def test_create_tenant_stores_key(client):
    with patch.object(app_module.ApiClient, "create_tenant",
                      return_value={"id": "t1", "apiKey": "chave-123"}):
        response = client.post("/agencia/tenant", data={"name": "Agência"}, follow_redirects=True)
    assert response.status_code == 200
    with client.session_transaction() as session:
        assert session["api_key"] == "chave-123"


def test_create_tenant_error_is_shown(client):
    with patch.object(app_module.ApiClient, "create_tenant",
                      side_effect=ApiError(400, {"title": "Bad Request", "detail": "name"}, "")):
        response = client.post("/agencia/tenant", data={"name": ""})
    assert response.status_code == 200
    assert b"Bad Request" in response.data


def test_agencia_busca_renders_hotels(client):
    with patch.object(app_module.BrokerClient, "search",
                      return_value={"hotels": [{"hotelId": 1, "name": "Serra Negra",
                                                "minNightlyRate": 250.0, "currency": "BRL"}]}):
        response = client.get("/agencia/busca?city=serra-negra&checkin=2027-04-10"
                              "&checkout=2027-04-13&adults=1&children=0")
    assert response.status_code == 200
    assert b"Serra Negra" in response.data


def test_agencia_busca_shows_problem(client):
    with patch.object(app_module.BrokerClient, "search",
                      side_effect=ApiError(503, {"title": "Unavailable", "detail": "broker"}, "")):
        response = client.get("/agencia/busca?city=x&checkin=2027-04-10"
                              "&checkout=2027-04-13&adults=1&children=0")
    assert b"Unavailable" in response.data


def test_agencia_reservas_lists_bookings(client):
    booking = {"id": "12345678-aaaa", "status": "CONFIRMED", "checkIn": "2027-04-10",
               "checkOut": "2027-04-13", "totalAmount": 993.0, "currency": "BRL",
               "commissionAmount": 119.16}
    with patch.object(app_module.ApiClient, "bookings", return_value=[booking]):
        response = client.get("/agencia/reservas")
    assert b"CONFIRMED" in response.data
    assert b"2027-04-10" in response.data
    assert b"119.16" in response.data


def test_agencia_reservas_without_key_shows_error(client):
    with patch.object(app_module.ApiClient, "bookings",
                      side_effect=ApiError(401, {"title": "Unauthorized", "detail": "key"}, "")):
        response = client.get("/agencia/reservas")
    assert b"Unauthorized" in response.data


def test_agencia_faturas_lists_invoices(client):
    invoice = {"month": "2027-04", "amountCents": 1000, "status": "OPEN", "dueDate": "2027-05-15"}
    with patch.object(app_module.ApiClient, "invoices", return_value=[invoice]):
        response = client.get("/agencia/faturas")
    assert b"2027-04" in response.data


def test_usuario_busca_lists_hotels(client):
    with patch.object(app_module.BrokerClient, "search",
                      return_value={"hotels": [{"hotelId": 1, "name": "Hotel Teste",
                                                "minNightlyRate": 200.0, "currency": "BRL"}]}):
        response = client.get("/usuario/busca?city=serra-negra&checkin=2027-04-10"
                              "&checkout=2027-04-13&adults=1&children=0")
    assert b"Hotel Teste" in response.data


def test_usuario_hotel_lists_rooms(client):
    with patch.object(app_module.BrokerClient, "hotel",
                      return_value={"name": "Hotel Teste",
                                    "rooms": [{"id": 1, "name": "Standard", "maxAdults": 2}]}):
        response = client.get("/usuario/hotel/1")
    assert b"Standard" in response.data


def test_usuario_avaliar_shows_total(client):
    quote = {"totalAmount": 300.0, "currency": "BRL",
             "nights": [{"date": "2027-04-10", "adult": 100.0, "child": 0.0}]}
    with patch.object(app_module.BrokerClient, "quote", return_value=quote):
        response = client.get("/usuario/avaliar/1/1")
    assert b"300.0" in response.data


def test_usuario_reservar_requires_key(client):
    response = client.post("/usuario/reservar", data={
        "hotel_id": "1", "room_id": "1", "rate_plan_id": "1",
        "checkin": "2027-04-10", "checkout": "2027-04-13", "adults": "1", "children": "0",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"API key" in response.data
