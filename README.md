# Protótipo visual de reservas (Flask)

Duas visões navegáveis sobre o **backend real** — nada mockado:

| Visão | Rota | Contrato | O que faz |
|---|---|---|---|
| **Agência** | `/agencia` | serviço v2 (`X-Api-Key`) + broker v1 | cria tenant, busca, hold/confirm, reservas, faturas |
| **Usuário** | `/usuario` | broker v1 | busca, detalhe do hotel, cotação, reserva |

## Como rodar

Pré-requisitos: Docker, Java 25, os jars de `testecvc-quarkus` e `testecvc-broker-quarkus` buildados.

```bash
# 1. Postgres para cada serviço
docker run -d --name pg-broker -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=broker -p 5433:5432 postgres:16-alpine
docker run -d --name pg-api    -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=api    -p 5434:5432 postgres:16-alpine

# 2. Broker (8081)
cd ../testecvc-broker-quarkus
QUARKUS_DATASOURCE_JDBC_URL=jdbc:postgresql://localhost:5433/broker \
QUARKUS_DATASOURCE_USERNAME=postgres QUARKUS_DATASOURCE_PASSWORD=postgres \
java -jar target/quarkus-app/quarkus-run.jar

# 3. Serviço (8080)
cd ../testecvc-quarkus
bash generate_jwtkeys.sh   # uma vez: chaves JWT
QUARKUS_DATASOURCE_JDBC_URL=jdbc:postgresql://localhost:5434/api \
QUARKUS_DATASOURCE_USERNAME=postgres QUARKUS_DATASOURCE_PASSWORD=postgres \
BROKER_V1_URL=http://localhost:8081 \
java -jar target/quarkus-app/quarkus-run.jar

# 4. Protótipo
python3 -m venv .venv-proto
.venv-proto/bin/pip install -r requirements.txt
.venv-proto/bin/python app.py
```

O app escuta em `0.0.0.0:5000`, então também é acessível pelo IP da máquina (útil quando
API e broker rodam no WSL e o browser está no Windows).

| Onde está o browser | URL |
|---|---|
| mesma máquina / WSL2 com port forward | <http://localhost:5000> |
| outro host da rede | `http://<ip-da-maquina>:5000` |

## Configuração

| Variável | Padrão | Uso |
|---|---|---|
| `API_BASE_URL` | `http://localhost:8080` | serviço de reservas (v2) |
| `BROKER_BASE_URL` | `http://localhost:8081` | broker (v1 e v2) |
| `BROKER_API_KEY` | `admin-key-dev` | catálogo + holds confirmados |
| `BROKER_API_CLIENT_ID` | `461d3ef0-…` (dev-admin) | `apiClientId` exigido no body do hold |

## Testes

```bash
.venv-proto/bin/python -m pytest tests -q --cov=app --cov=client --cov-fail-under=80
```

21 testes, cobertura ≥ 80%.

## Fluxo de reserva

`POST /v2/holds` → `POST /v2/holds/{id}/confirm` (com o mesmo body do hold). O serviço
precifica pelo broker v1, grava o `Booking` no próprio domínio (tenant, `holdId`, comissão)
e confirma o hold no broker.

A visão **Agência → Reservas** lê `GET /v2/bookings` do **serviço** — preço, comissão e
status são do nosso domínio; o `holdId` do broker não é exposto à agência.

> Requer o PR #58 do `testecvc-quarkus` (réplica no domínio + `X-Api-Key` no broker).
