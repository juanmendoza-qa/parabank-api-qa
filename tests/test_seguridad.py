import pytest
import requests

from conftest import CLIENTE_ID

ISSUES = "https://github.com/juanmendoza-qa/parabank-api-qa/issues"
SIN_ACCESO = (401, 403)


def defecto(numero, resumen):
    return pytest.mark.xfail(
        reason=f"{resumen}: {ISSUES}/{numero}", raises=AssertionError, strict=True
    )


@defecto(10, "Permite transferir sin autenticacion")
def test_transferir_sin_sesion_se_rechaza(base, nueva_cuenta):
    origen, destino = nueva_cuenta(), nueva_cuenta()

    r = requests.post(
        f"{base}/transfer",
        params={"fromAccountId": origen, "toAccountId": destino, "amount": "1"},
        timeout=30,
    )

    assert r.status_code in SIN_ACCESO, f"codigo={r.status_code}"


@pytest.mark.parametrize("ruta", [
    pytest.param(f"customers/{CLIENTE_ID}", id="datos-personales",
                 marks=defecto(11, "Expone datos personales y SSN")),
    pytest.param(f"customers/{CLIENTE_ID}/accounts", id="cuentas",
                 marks=defecto(12, "Expone cuentas y saldos")),
])
def test_consultar_sin_sesion_se_rechaza(base, ruta):
    r = requests.get(f"{base}/{ruta}", timeout=30)

    assert r.status_code in SIN_ACCESO, f"codigo={r.status_code}"


@defecto(13, "Sin limite observable de intentos de login")
def test_login_se_limita_tras_intentos_fallidos(base):
    for intento in range(10):
        requests.get(f"{base}/login/john/mala{intento}", timeout=30)

    r = requests.get(f"{base}/login/john/demo", timeout=30)

    assert r.status_code in (400, 401, 403, 429), f"codigo={r.status_code}"


def test_login_no_revela_si_el_usuario_existe(base):
    existe = requests.get(f"{base}/login/john/incorrecta", timeout=30)
    no_existe = requests.get(f"{base}/login/noexiste123/incorrecta", timeout=30)

    assert 400 <= existe.status_code < 500
    assert (existe.status_code, existe.text) == (no_existe.status_code, no_existe.text)


def test_id_con_formato_invalido_no_revela_detalles(base):
    r = requests.get(f"{base}/accounts/abc", timeout=30)

    assert 400 <= r.status_code < 500
    assert "Exception" not in r.text
