import os
from decimal import Decimal

import pytest
import requests

BASE = os.getenv("PARABANK_URL", "http://localhost:8080/parabank/services/bank")
CLIENTE_ID = 12212


@pytest.fixture(scope="session", autouse=True)
def datos_iniciales():
    r = requests.post(f"{BASE}/initializeDB", timeout=60)
    assert r.status_code == 204, r.text


@pytest.fixture
def base():
    return BASE


@pytest.fixture
def api():
    with requests.Session() as sesion:
        sesion.headers.update({"Accept": "application/json"})
        yield sesion


@pytest.fixture
def saldo(api):
    def leer(cuenta_id):
        r = api.get(f"{BASE}/accounts/{cuenta_id}", timeout=30)
        assert r.status_code == 200, r.text
        return Decimal(str(r.json(parse_float=Decimal)["balance"]))
    return leer


@pytest.fixture
def nueva_cuenta(api):
    def crear():
        r = api.get(f"{BASE}/customers/{CLIENTE_ID}/accounts", timeout=30)
        assert r.status_code == 200, r.text
        fondos = max(r.json(), key=lambda c: c["balance"])
        r = api.post(
            f"{BASE}/createAccount",
            params={"customerId": CLIENTE_ID, "newAccountType": 0, "fromAccountId": fondos["id"]},
            timeout=30,
        )
        assert r.status_code == 200, r.text
        return r.json()["id"]
    return crear
