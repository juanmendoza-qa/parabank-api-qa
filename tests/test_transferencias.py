from decimal import Decimal

import pytest

ISSUES = "https://github.com/juanmendoza-qa/parabank-api-qa/issues"


def defecto(numero, resumen):
    return pytest.mark.xfail(
        reason=f"{resumen}: {ISSUES}/{numero}", raises=AssertionError, strict=True
    )


def test_transferencia_valida_mueve_el_saldo(api, base, saldo, nueva_cuenta):
    origen, destino = nueva_cuenta(), nueva_cuenta()
    monto = Decimal("10.50")
    antes_origen, antes_destino = saldo(origen), saldo(destino)

    r = api.post(
        f"{base}/transfer",
        params={"fromAccountId": origen, "toAccountId": destino, "amount": str(monto)},
        timeout=30,
    )

    assert r.status_code == 200, r.text
    assert saldo(origen) == antes_origen - monto
    assert saldo(destino) == antes_destino + monto


@pytest.mark.parametrize("monto", [
    pytest.param("0", id="cero", marks=defecto(3, "Acepta monto cero")),
    pytest.param("-10", id="negativo", marks=defecto(1, "Monto negativo invierte el dinero")),
    pytest.param("1000000", id="mayor-que-el-saldo", marks=defecto(2, "Acepta mas que el saldo")),
    pytest.param("abc", id="no-numerico"),
])
def test_monto_invalido_se_rechaza(api, base, saldo, nueva_cuenta, monto):
    origen, destino = nueva_cuenta(), nueva_cuenta()
    antes = (saldo(origen), saldo(destino))

    r = api.post(
        f"{base}/transfer",
        params={"fromAccountId": origen, "toAccountId": destino, "amount": monto},
        timeout=30,
    )

    despues = (saldo(origen), saldo(destino))
    detalle = f"codigo={r.status_code} cuerpo={r.text[:200]} antes={antes} despues={despues}"
    assert despues == antes, detalle
    assert 400 <= r.status_code < 500, detalle


@pytest.mark.parametrize("campo", [
    pytest.param("fromAccountId", id="origen-inexistente"),
    pytest.param("toAccountId", id="destino-inexistente"),
])
def test_cuenta_inexistente_se_rechaza(api, base, saldo, nueva_cuenta, campo):
    origen, destino = nueva_cuenta(), nueva_cuenta()
    antes = (saldo(origen), saldo(destino))
    params = {"fromAccountId": origen, "toAccountId": destino, "amount": "10"}
    params[campo] = 999999999

    r = api.post(f"{base}/transfer", params=params, timeout=30)

    despues = (saldo(origen), saldo(destino))
    detalle = f"codigo={r.status_code} cuerpo={r.text[:200]} antes={antes} despues={despues}"
    assert despues == antes, detalle
    assert 400 <= r.status_code < 500, detalle
