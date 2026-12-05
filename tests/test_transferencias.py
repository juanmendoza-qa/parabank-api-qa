from decimal import Decimal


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
