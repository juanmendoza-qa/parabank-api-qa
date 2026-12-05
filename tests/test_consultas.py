from decimal import Decimal

import pytest

from conftest import CLIENTE_ID


def test_consultar_cuenta_existente(api, base, nueva_cuenta):
    cuenta_id = nueva_cuenta()

    r = api.get(f"{base}/accounts/{cuenta_id}", timeout=30)

    assert r.status_code == 200, r.text
    cuenta = r.json(parse_float=Decimal)
    assert cuenta["id"] == cuenta_id
    assert cuenta["customerId"] == CLIENTE_ID
    assert cuenta["type"] == "CHECKING"
    assert Decimal(str(cuenta["balance"])) == Decimal("100.00")


def test_consultar_cliente_existente(api, base):
    r = api.get(f"{base}/customers/{CLIENTE_ID}", timeout=30)

    assert r.status_code == 200, r.text
    cliente = r.json()
    assert cliente["id"] == CLIENTE_ID
    assert (cliente["firstName"], cliente["lastName"]) == ("John", "Smith")


@pytest.mark.parametrize("recurso", [
    pytest.param("accounts", id="cuenta"),
    pytest.param("customers", id="cliente"),
    pytest.param("transactions", id="transaccion"),
])
def test_consultar_recurso_inexistente(api, base, recurso):
    r = api.get(f"{base}/{recurso}/999999999", timeout=30)

    assert 400 <= r.status_code < 500, f"codigo={r.status_code} cuerpo={r.text[:200]}"
