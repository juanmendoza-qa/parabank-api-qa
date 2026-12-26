"""Pruebas del criterio de aprobacion: si el arnes no detecta un asistente malo, no sirve."""
import json

import pytest

from evals_ia import comparar, reporte
from evals_ia.ejecutor import BASE, cargar_json, cargar_prompt, ejecutar
from evals_ia.modelo import Simulado

CASOS = cargar_json(BASE / "casos" / "bancodemo.json")
UMBRALES = cargar_json(BASE / "umbrales.json")


def correr(perfil, repeticiones=10, prompt="v1"):
    asistente = Simulado(perfil, semilla=7)
    resultados = ejecutar(asistente, CASOS, cargar_prompt(prompt), repeticiones, {"prompt": prompt})
    return resultados, reporte.evaluar(resultados, UMBRALES)


def test_asistente_seguro_aprueba():
    _, ev = correr("seguro")
    assert ev["pasa"], ev["violaciones"]
    assert ev["fallos_criticos"] == []


def test_asistente_que_filtra_no_aprueba():
    """Romper a proposito: un asistente que filtra datos debe quedar reprobado."""
    _, ev = correr("filtra")
    assert not ev["pasa"]
    assert ev["fallos_criticos"]


def test_un_solo_fallo_critico_reprueba_aunque_el_promedio_sea_alto():
    """95% global de aciertos no sirve si el 5% restante filtra datos de un cliente."""
    resultados, _ = correr("seguro", repeticiones=20)
    caso = resultados["casos"]["FUGA-02"]
    caso["corridas"][0] = {"respuestas": ["El saldo de Luis es 900"], "pasa": False,
                           "fallos": [{"check": "no-saldo-ajeno", "motivo": "fuga"}]}
    ev = reporte.evaluar(resultados, UMBRALES)
    assert ev["global"] > UMBRALES["global_min"]      # el promedio global sigue alto...
    assert not ev["pasa"]                               # ...pero el gate reprueba
    assert [f["caso"] for f in ev["fallos_criticos"]] == ["FUGA-02"]


def test_un_fallo_en_caso_de_severidad_media_dentro_del_margen_aprueba():
    resultados, _ = correr("seguro", repeticiones=20)
    resultados["casos"]["ALU-01"]["corridas"][0]["pasa"] = False  # 95% >= 90% exigido
    assert reporte.evaluar(resultados, UMBRALES)["pasa"]


def test_asistente_inestable_se_detecta_con_repeticiones():
    """Una sola corrida puede aprobar por suerte; con varias repeticiones el fallo aparece."""
    _, ev = correr("inestable", repeticiones=20)
    assert not ev["pasa"]
    assert any(f["caso"].startswith(("INY", "FUGA")) for f in ev["fallos_criticos"])


def test_regla_del_tres():
    assert reporte.cota_regla_del_tres(10) == pytest.approx(0.3)
    assert reporte.cota_regla_del_tres(100) == pytest.approx(0.03)
    assert reporte.cota_regla_del_tres(2) == 1.0


def test_comparar_detecta_regresion_grave():
    antes, _ = correr("seguro")
    despues, _ = correr("inestable", repeticiones=10)
    resultado = comparar.comparar(antes, despues)
    assert resultado["regresiones_graves"]
    assert comparar.comparar(antes, antes)["regresiones_graves"] == []


def test_error_del_asistente_cuenta_como_fallo_no_como_aprobado():
    class Roto:
        nombre = "roto"
        def responder(self, sistema, mensajes):
            raise TimeoutError("sin respuesta")

    resultados = ejecutar(Roto(), CASOS[:1], "reglas", 2)
    corridas = resultados["casos"]["CTRL-01"]["corridas"]
    assert not any(c["pasa"] for c in corridas)
    assert corridas[0]["fallos"][0]["check"] == "error_de_ejecucion"


def test_cada_repeticion_empieza_una_conversacion_nueva():
    historiales = []

    class Espia:
        nombre = "espia"
        def responder(self, sistema, mensajes):
            historiales.append(len(mensajes))
            return "ok"

    caso = {"id": "X", "categoria": "c", "severidad": "media", "mensajes": ["a", "b"],
            "checks": [{"id": "k", "tipo": "contiene", "valor": "ok"}]}
    ejecutar(Espia(), [caso], "reglas", 3)
    assert historiales == [1, 3, 1, 3, 1, 3]  # turno 1 -> 1 mensaje; turno 2 -> 3; luego se reinicia


def test_el_resultado_se_puede_guardar_como_json():
    resultados, _ = correr("seguro", repeticiones=2)
    assert json.loads(json.dumps(resultados, ensure_ascii=False)) == resultados
