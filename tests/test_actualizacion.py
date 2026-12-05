import pytest

from conftest import CLIENTE_ID
from test_transferencias import defecto


def leer_cliente(api, base):
    r = api.get(f"{base}/customers/{CLIENTE_ID}", timeout=30)
    assert r.status_code == 200, r.text
    return r.json()


def datos_para_actualizar(cliente):
    return {
        "firstName": cliente["firstName"],
        "lastName": cliente["lastName"],
        **cliente["address"],
        "phoneNumber": cliente["phoneNumber"],
        "ssn": cliente["ssn"],
        "username": "john",
        "password": "demo",
    }


def test_actualizar_cliente_persiste_y_es_idempotente(api, base):
    antes = leer_cliente(api, base)
    params = datos_para_actualizar(antes)
    params.update(city="Santiago", phoneNumber="555-0100")
    esperado = {**antes,
                "address": {**antes["address"], "city": "Santiago"},
                "phoneNumber": "555-0100"}

    for intento in (1, 2):
        r = api.post(f"{base}/customers/update/{CLIENTE_ID}", params=params, timeout=30)

        assert r.status_code == 200, f"intento={intento} {r.text[:200]}"
        assert leer_cliente(api, base) == esperado, f"intento={intento}"


@pytest.mark.parametrize("campo", ["firstName", "lastName", "phoneNumber"])
@defecto(5, 'Sin campo obligatorio responde 500')
def test_actualizar_sin_campo_obligatorio_se_rechaza(api, base, campo):
    antes = leer_cliente(api, base)
    params = datos_para_actualizar(antes)
    del params[campo]

    r = api.post(f"{base}/customers/update/{CLIENTE_ID}", params=params, timeout=30)

    despues = leer_cliente(api, base)
    cambiados = [c for c in antes if antes[c] != despues[c]]
    detalle = f"codigo={r.status_code} cuerpo={r.text[:200]} campos_cambiados={cambiados}"
    assert despues == antes, detalle
    assert 400 <= r.status_code < 500, detalle


@defecto(6, 'Cliente inexistente responde 200')
def test_actualizar_cliente_inexistente_se_rechaza(api, base):
    antes = leer_cliente(api, base)

    r = api.post(f"{base}/customers/update/999999999",
                 params=datos_para_actualizar(antes), timeout=30)

    assert leer_cliente(api, base) == antes
    assert 400 <= r.status_code < 500, f"codigo={r.status_code} cuerpo={r.text[:200]}"
