"""Protótipo visual de reservas — duas visões, backend real.

- **Agência** (`/agencia`): cria tenant (API key), busca, cotação, hold+confirm,
  lista reservas, cancela, vê faturas. Consome serviço v2 + broker v1.
- **Usuário** (`/usuario`): busca, vê detalhe do hotel, reserva e consulta.
  Consome o catálogo v1 do broker.

Nada é mockado: preço, estados e erros vêm do backend (API 8080 + broker 8081).
"""
from __future__ import annotations

import os

from flask import Flask, flash, redirect, render_template_string, request, session, url_for

from client import ApiClient, ApiError, BrokerClient

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "prototipo-dev-nao-usar-em-producao")

BASE = """
<!doctype html>
<html lang="pt-BR"><head>
<meta charset="utf-8"><title>{{ title }} — Protótipo de Reservas</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem}
 nav a{margin-right:1rem} table{border-collapse:collapse;width:100%}
 th,td{border:1px solid #ccc;padding:.4rem;text-align:left}
 .erro{background:#fee;border:1px solid #c00;padding:.6rem;border-radius:4px}
 .ok{background:#efe;border:1px solid #0a0;padding:.6rem;border-radius:4px}
 form{margin:1rem 0} label{margin-right:.5rem}
 input{margin-right:1rem;width:9rem}
</style></head><body>
<nav><a href="/">Início</a><a href="/agencia">Agência</a><a href="/usuario">Usuário</a></nav>
<h1>{{ title }}</h1>
{% for m in get_flashed_messages(with_categories=true) %}
 <div class="{{ 'erro' if m[0]=='error' else 'ok' }}">{{ m[1] }}</div>
{% endfor %}
{{ body|safe }}
</body></html>
"""


def render(title: str, body: str):
    return render_template_string(BASE, title=title, body=body)


def broker() -> BrokerClient:
    return BrokerClient.from_env()


def api() -> ApiClient:
    return ApiClient.from_env().__class__(
        base_url=ApiClient.from_env().base_url, api_key=session.get("api_key")
    )


def _error_page(exc: ApiError) -> str:
    trace = f"<p><small>traceId: {exc.trace_id}</small></p>" if exc.trace_id else ""
    return (f"<div class='erro'><b>{exc.status} {exc.title}</b>"
            f"<p>{exc.detail}</p>{trace}</div>")


@app.get("/")
def home():
    return render("Protótipo de Reservas", """
<p>Duas visões, mesmo backend real:</p>
<ul>
 <li><a href="/agencia">Agência</a> — API key, hold/confirm, reservas e faturas (contrato v2)</li>
 <li><a href="/usuario">Usuário</a> — busca e reserva do hóspede (catálogo v1)</li>
</ul>""")


# --- Agência ---------------------------------------------------------------

@app.get("/agencia")
def agencia_home():
    body = f"""
<p>API key atual: <code>{session.get('api_key', '(nenhuma)')[:12]}...</code></p>
<form method="post" action="/agencia/tenant">
 <label>Nome da agência <input name="name" value="Agência Protótipo" required></label>
 <button>Criar agência e obter API key</button>
</form>
<form method="post" action="/agencia/key">
 <label>Ou cole uma API key <input name="api_key" required></label>
 <button>Usar</button>
</form>
<p><a href="/agencia/busca">Ir para a busca →</a></p>
"""
    return render("Agência", body)


@app.post("/agencia/tenant")
def agencia_tenant():
    try:
        data = api().create_tenant(request.form["name"])
    except ApiError as exc:
        return render("Agência", _error_page(exc))
    session["api_key"] = data["apiKey"]
    session["tenant_id"] = data["id"]
    flash(f"Agência criada. Guarde a API key: {data['apiKey']}", "ok")
    return redirect(url_for("agencia_home"))


@app.post("/agencia/key")
def agencia_key():
    session["api_key"] = request.form["api_key"].strip()
    flash("API key definida.", "ok")
    return redirect(url_for("agencia_home"))


@app.get("/agencia/busca")
def agencia_busca():
    result = None
    error = None
    if request.args.get("city"):
        try:
            result = broker().search(request.args["city"], request.args["checkin"],
                                     request.args["checkout"], int(request.args["adults"]),
                                     int(request.args["children"]))
        except ApiError as exc:
            error = _error_page(exc)
    body = """
<form method="get" action="/agencia/busca">
 <label>Cidade <input name="city" value="serra-negra" required></label>
 <label>Check-in <input name="checkin" value="2027-04-10" required></label>
 <label>Check-out <input name="checkout" value="2027-04-13" required></label>
 <label>Adultos <input name="adults" type="number" value="1" min="1" required></label>
 <label>Crianças <input name="children" type="number" value="0" min="0" required></label>
 <button>Buscar</button>
</form>
"""
    if error:
        body += error
    if result is not None:
        rows = "".join(
            f"<tr><td>{h['hotelId']}</td><td>{h.get('hotelName', h.get('name'))}</td>"
            f"<td>{h.get('roomTypeName')}</td><td>{h.get('totalAmount')}</td>"
            f"<td>{h.get('currency')}</td></tr>"
            for h in result.get("items", result.get("hotels", []))
        )
        body += ("<table><tr><th>Hotel</th><th>Nome</th><th>Quarto</th>"
                 "<th>Total</th><th>Moeda</th></tr>" + rows + "</table>")
    return render("Agência — busca", body)


@app.get("/agencia/reservas")
def agencia_reservas():
    """Reservas firmes do broker (hold confirmado). O serviço ainda não persiste
    a reserva no próprio domínio — ver tarefa de lacuna no Beads."""
    body = '<p><a href="/agencia">← voltar</a></p>'
    checkin = request.args.get("checkin", "2027-01-01")
    checkout = request.args.get("checkout", "2027-12-31")
    try:
        items = broker().bookings(checkin, checkout)
    except ApiError as exc:
        return render("Agência — reservas", body + _error_page(exc))
    if not items:
        return render("Agência — reservas", body + "<p>Nenhuma reserva confirmada no período.</p>")
    rows = "".join(
        f"<tr><td>{b['holdId'][:8]}</td><td>{b['roomTypeId']}</td><td>{b['ratePlanId']}</td>"
        f"<td>{b['checkIn']}</td><td>{b['checkOut']}</td><td>{b['nights']}</td>"
        f"<td>{b['confirmedAt'][:19]}</td></tr>"
        for b in items
    )
    body += (f"<p>Período {checkin} → {checkout}</p>"
             "<table><tr><th>Hold</th><th>Quarto</th><th>Plano</th><th>Check-in</th>"
             f"<th>Check-out</th><th>Noites</th><th>Confirmado em</th></tr>{rows}</table>")
    return render("Agência — reservas", body)


@app.get("/agencia/faturas")
def agencia_faturas():
    body = '<p><a href="/agencia">← voltar</a></p>'
    try:
        items = api().invoices()
    except ApiError as exc:
        return render("Agência — faturas", body + _error_page(exc))
    if not items:
        return render("Agência — faturas", body + "<p>Nenhuma fatura.</p>")
    rows = "".join(
        f"<tr><td>{i['month']}</td><td>{i['amountCents']}</td><td>{i['status']}</td>"
        f"<td>{i['dueDate']}</td></tr>" for i in items
    )
    body += f"<table><tr><th>Mês</th><th>Valor (centavos)</th><th>Status</th><th>Vencimento</th></tr>{rows}</table>"
    return render("Agência — faturas", body)


# --- Usuário ---------------------------------------------------------------

@app.get("/usuario")
def usuario_home():
    return render("Usuário", """
<p>Busque um hotel e veja as opções do catálogo real do broker.</p>
<form method="get" action="/usuario/busca">
 <label>Cidade <input name="city" value="serra-negra" required></label>
 <label>Check-in <input name="checkin" value="2027-04-10" required></label>
 <label>Check-out <input name="checkout" value="2027-04-13" required></label>
 <label>Adultos <input name="adults" type="number" value="1" min="1" required></label>
 <label>Crianças <input name="children" type="number" value="0" min="0" required></label>
 <button>Buscar</button>
</form>""")


@app.get("/usuario/busca")
def usuario_busca():
    try:
        result = broker().search(request.args["city"], request.args["checkin"],
                                 request.args["checkout"], int(request.args["adults"]),
                                 int(request.args["children"]))
    except ApiError as exc:
        return render("Usuário — busca", _error_page(exc) + '<p><a href="/usuario">← voltar</a></p>')
    hotels = result.get("items", result.get("hotels", []))
    cards = "".join(
        f"<li><b>{h.get('hotelName', h.get('name'))}</b> — "
        f"{h.get('roomTypeName')} por {h.get('totalAmount')} {h.get('currency')} "
        f"<a href='/usuario/hotel/{h['hotelId']}'>ver detalhes</a></li>"
        for h in hotels
    )
    body = f"<ul>{cards}</ul>" if hotels else "<p>Nenhum hotel encontrado.</p>"
    return render("Usuário — busca", body + '<p><a href="/usuario">← voltar</a></p>')


@app.get("/usuario/hotel/<int:hotel_id>")
def usuario_hotel(hotel_id: int):
    try:
        hotel = broker().hotel(hotel_id)
    except ApiError as exc:
        return render("Usuário — hotel", _error_page(exc) + '<p><a href="/usuario">← voltar</a></p>')
    rooms = "".join(
        f"<li>{room['name']} (até {room.get('maxAdults')} adultos) — "
        f"<a href='/usuario/avaliar/{hotel_id}/{room['id']}'>cotar</a></li>"
        for room in hotel.get("rooms", [])
    )
    return render("Usuário — hotel", f"<h2>{hotel.get('name', hotel_id)}</h2><ul>{rooms}</ul>"
                  '<p><a href="/usuario">← voltar</a></p>')


@app.get("/usuario/avaliar/<int:hotel_id>/<int:room_id>")
def usuario_avaliar(hotel_id: int, room_id: int):
    checkin = request.args.get("checkin", "2027-04-10")
    checkout = request.args.get("checkout", "2027-04-13")
    adults = int(request.args.get("adults", 1))
    children = int(request.args.get("children", 0))
    rate_plan_id = int(request.args.get("rate_plan_id", 1))
    try:
        quote = broker().quote(hotel_id, room_id, rate_plan_id, checkin, checkout, adults, children)
    except ApiError as exc:
        return render("Usuário — cotação", _error_page(exc) + '<p><a href="/usuario">← voltar</a></p>')
    nights = "".join(
        f"<tr><td>{n['date']}</td><td>{n['adult']}</td><td>{n['child']}</td></tr>"
        for n in quote.get("nights", [])
    )
    body = f"""
<p>Total: <b>{quote.get('totalAmount')} {quote.get('currency')}</b></p>
<table><tr><th>Noite</th><th>Adulto</th><th>Criança</th></tr>{nights}</table>
<form method="post" action="/usuario/reservar">
 <input type="hidden" name="hotel_id" value="{hotel_id}">
 <input type="hidden" name="room_id" value="{room_id}">
 <input type="hidden" name="rate_plan_id" value="{rate_plan_id}">
 <input type="hidden" name="checkin" value="{checkin}">
 <input type="hidden" name="checkout" value="{checkout}">
 <input type="hidden" name="adults" value="{adults}">
 <input type="hidden" name="children" value="{children}">
 <button>Reservar</button>
</form>
<p><a href="/usuario">← voltar</a></p>"""
    return render("Usuário — cotação", body)


@app.post("/usuario/reservar")
def usuario_reservar():
    api_key = session.get("api_key")
    if not api_key:
        flash("Defina uma API key em Agência antes de reservar.", "error")
        return redirect(url_for("agencia_home"))
    client = ApiClient(base_url=ApiClient.from_env().base_url, api_key=api_key)
    try:
        hold = client.hold(os.environ.get("BROKER_API_CLIENT_ID",
                                          "461d3ef0-03b7-44d2-9377-dd18f06dd379"),
                           int(request.form["room_id"]),
                           int(request.form["rate_plan_id"]), request.form["checkin"],
                           request.form["checkout"])
        client.confirm_hold(hold["holdId"])
    except ApiError as exc:
        return render("Usuário — reservar", _error_page(exc) + '<p><a href="/usuario">← voltar</a></p>')
    flash("Reserva criada (hold confirmado). Veja em Agência → Reservas.", "ok")
    return redirect(url_for("agencia_reservas"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
