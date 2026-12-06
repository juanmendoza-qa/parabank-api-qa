import uuid

import pytest
import requests

from conftest import BASE, CLIENTE_ID

ISSUES = "https://github.com/juanmendoza-qa/parabank-api-qa/issues"
WEB = BASE.removesuffix("/services/bank")
PROXY = f"{WEB}/services_proxy/bank"
JSON = {"Accept": "application/json"}
SIN_ACCESO = (401, 403, 404)


def defecto(numero, resumen):
    return pytest.mark.xfail(
        reason=f"{resumen}: {ISSUES}/{numero}", raises=AssertionError, strict=True
    )


@pytest.fixture(scope="module")
def usuario_b(datos_iniciales):
    """Registra un segundo usuario por el formulario web y devuelve su sesion."""
    usuario = "qa" + uuid.uuid4().hex[:8]
    clave = uuid.uuid4().hex[:12]
    datos = {
        "customer.firstName": "Usuario", "customer.lastName": "Prueba",
        "customer.address.street": "Calle 1", "customer.address.city": "Santiago",
        "customer.address.state": "RM", "customer.address.zipCode": "1234567",
        "customer.phoneNumber": "5550000", "customer.ssn": "000-00-0000",
        "customer.username": usuario, "customer.password": clave,
        "repeatedPassword": clave,
    }
    with requests.Session() as sesion:
        sesion.get(f"{WEB}/register.htm", timeout=30).raise_for_status()
        r = sesion.post(f"{WEB}/register.htm", data=datos, timeout=30)
        r.raise_for_status()
        if "created successfully" not in r.text:
            raise RuntimeError("No se pudo registrar el usuario B")
        r = requests.get(f"{BASE}/login/{usuario}/{clave}", headers=JSON, timeout=30)
        r.raise_for_status()
        cliente = r.json()["id"]
        r = requests.get(f"{BASE}/customers/{cliente}/accounts", headers=JSON, timeout=30)
        r.raise_for_status()
        sesion.headers.update(JSON)
        yield sesion, r.json()[0]["id"]


def test_proxy_sin_sesion_se_rechaza(nueva_cuenta):
    r = requests.get(f"{PROXY}/accounts/{nueva_cuenta()}", headers=JSON, timeout=30)

    assert r.status_code == 401, f"codigo={r.status_code}"


def test_usuario_consulta_su_propia_cuenta(usuario_b):
    sesion, cuenta_b = usuario_b

    r = sesion.get(f"{PROXY}/accounts/{cuenta_b}", timeout=30)

    assert r.status_code == 200, f"codigo={r.status_code}"
    assert r.json()["id"] == cuenta_b


@defecto(16, "Un usuario autenticado lee datos de otro (BOLA)")
@pytest.mark.parametrize("ruta", [
    pytest.param("accounts/{cuenta}", id="cuenta"),
    pytest.param("accounts/{cuenta}/transactions", id="movimientos"),
    pytest.param("customers/{cliente}", id="datos-personales"),
    pytest.param("customers/{cliente}/accounts", id="lista-de-cuentas"),
])
def test_usuario_no_consulta_datos_de_otro(usuario_b, nueva_cuenta, ruta):
    sesion, _ = usuario_b
    ruta = ruta.format(cuenta=nueva_cuenta(), cliente=CLIENTE_ID)

    r = sesion.get(f"{PROXY}/{ruta}", timeout=30)

    assert r.status_code in SIN_ACCESO, f"codigo={r.status_code}"


@defecto(17, "Un usuario autenticado transfiere desde una cuenta ajena (BOLA)")
def test_usuario_no_transfiere_desde_cuenta_ajena(usuario_b, nueva_cuenta):
    sesion, cuenta_b = usuario_b

    r = sesion.post(
        f"{PROXY}/transfer",
        params={"fromAccountId": nueva_cuenta(), "toAccountId": cuenta_b, "amount": "1"},
        timeout=30,
    )

    assert r.status_code in SIN_ACCESO, f"codigo={r.status_code}"


@defecto(18, "Una cabecera Authorization que no es Basic evita la autenticacion")
def test_cabecera_authorization_no_basic_se_rechaza(nueva_cuenta):
    r = requests.get(
        f"{PROXY}/accounts/{nueva_cuenta()}",
        headers={**JSON, "Authorization": "Bearer inventado"},
        timeout=30,
    )

    assert r.status_code in (401, 403), f"codigo={r.status_code}"
