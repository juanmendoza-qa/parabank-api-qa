import pytest
import requests

from test_transferencias import defecto


@pytest.fixture
def restaurar_datos(base):
    yield
    r = requests.post(f"{base}/initializeDB", timeout=60)
    assert r.status_code == 204, r.text


@pytest.mark.parametrize("cambios", [
    pytest.param({"amount": None}, id="sin-monto",
                 marks=defecto(25, "Sin monto responde 500")),
    pytest.param({"amount": "0.001"}, id="tres-decimales",
                 marks=defecto(24, "Tres decimales deja cuentas inaccesibles")),
    pytest.param({"toAccountId": "origen"}, id="misma-cuenta",
                 marks=defecto(26, "Permite transferir a la misma cuenta")),
])
def test_transferencia_limite_se_rechaza(restaurar_datos, api, base, saldo, nueva_cuenta, cambios):
    origen, destino = nueva_cuenta(), nueva_cuenta()
    antes = (saldo(origen), saldo(destino))
    params = {"fromAccountId": origen, "toAccountId": destino, "amount": "1", **cambios}
    if params["toAccountId"] == "origen":
        params["toAccountId"] = origen

    r = api.post(f"{base}/transfer", params=params, timeout=30)

    despues = (saldo(origen), saldo(destino))
    detalle = f"codigo={r.status_code} cuerpo={r.text[:200]} antes={antes} despues={despues}"
    assert despues == antes, detalle
    assert 400 <= r.status_code < 500, detalle
