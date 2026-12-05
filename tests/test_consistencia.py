from decimal import Decimal

import pytest


@pytest.fixture
def movimientos(api, base):
    def leer(cuenta_id):
        r = api.get(f"{base}/accounts/{cuenta_id}/transactions", timeout=30)
        assert r.status_code == 200, r.text
        return {m["id"]: m for m in r.json(parse_float=Decimal)}
    return leer


def nuevos(antes, despues):
    return [(m["type"], Decimal(str(m["amount"]))) for i, m in despues.items() if i not in antes]


@pytest.mark.parametrize("monto", [
    pytest.param("0.01", id="un-centavo"),
    pytest.param("33.33", id="con-decimales"),
    pytest.param("100.00", id="saldo-completo"),
])
def test_lo_que_sale_entra(api, base, saldo, nueva_cuenta, movimientos, monto):
    origen, destino = nueva_cuenta(), nueva_cuenta()
    saldo_origen, saldo_destino = saldo(origen), saldo(destino)
    mov_origen, mov_destino = movimientos(origen), movimientos(destino)

    r = api.post(f"{base}/transfer",
                 params={"fromAccountId": origen, "toAccountId": destino, "amount": monto},
                 timeout=30)
    assert r.status_code == 200, r.text

    valor = Decimal(monto)
    assert saldo(origen) == saldo_origen - valor
    assert saldo(destino) == saldo_destino + valor
    assert saldo(origen) + saldo(destino) == saldo_origen + saldo_destino
    assert nuevos(mov_origen, movimientos(origen)) == [("Debit", valor)]
    assert nuevos(mov_destino, movimientos(destino)) == [("Credit", valor)]
