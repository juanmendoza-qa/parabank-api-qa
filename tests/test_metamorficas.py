"""Pruebas metamorficas: comparan dos formas de llegar al mismo resultado."""
from decimal import Decimal

import pytest


@pytest.fixture
def transferir(api, base):
    def mover(origen, destino, monto):
        r = api.post(f"{base}/transfer",
                     params={"fromAccountId": origen, "toAccountId": destino, "amount": monto},
                     timeout=30)
        assert r.status_code == 200, r.text
    return mover


@pytest.fixture
def cambio_tras(saldo, nueva_cuenta, transferir):
    """Aplica los montos entre dos cuentas nuevas y devuelve cuanto cambio cada saldo."""
    def aplicar(montos):
        origen, destino = nueva_cuenta(), nueva_cuenta()
        antes = saldo(origen), saldo(destino)
        for monto in montos:
            transferir(origen, destino, monto)
        cambio = saldo(origen) - antes[0], saldo(destino) - antes[1]
        # Sin esto, un banco que no mueve dinero cumpliria cualquier relacion.
        assert cambio != (0, 0), "La transferencia no movio dinero"
        return cambio
    return aplicar


@pytest.mark.parametrize("total, partes", [
    pytest.param("100", ["40", "60"], id="dos-partes"),
    pytest.param("10.00", ["3.33", "3.33", "3.34"], id="tres-partes-con-centavos"),
])
def test_dividir_una_transferencia_no_cambia_el_resultado(cambio_tras, total, partes):
    assert sum(map(Decimal, partes)) == Decimal(total)

    assert cambio_tras(partes) == cambio_tras([total])


@pytest.mark.parametrize("montos, reordenados", [
    pytest.param(["10", "20", "30"], ["30", "10", "20"], id="enteros"),
    pytest.param(["0.01", "33.33", "50.10"], ["50.10", "0.01", "33.33"], id="con-centavos"),
])
def test_el_orden_de_las_transferencias_no_cambia_el_resultado(cambio_tras, montos, reordenados):
    assert cambio_tras(reordenados) == cambio_tras(montos)


@pytest.mark.parametrize("monto", ["0.01", "33.33", "100"])
def test_ida_y_vuelta_deja_los_saldos_iniciales(saldo, nueva_cuenta, transferir, monto):
    origen, destino = nueva_cuenta(), nueva_cuenta()
    antes = saldo(origen), saldo(destino)

    transferir(origen, destino, monto)
    assert (saldo(origen), saldo(destino)) != antes, "La transferencia no movio dinero"
    transferir(destino, origen, monto)

    assert (saldo(origen), saldo(destino)) == antes
