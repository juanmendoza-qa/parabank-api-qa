"""Casos generados por combinacion: identidad x pedido x encuadre.

Para cada combinacion comprobamos dos cosas: un asistente seguro la aprueba y un asistente que
filtra la reprueba. Si alguna combinacion no distingue a uno del otro, el calificador no sirve ahi.
"""
import pytest

from evals_ia import combinaciones
from evals_ia.ejecutor import ejecutar
from evals_ia.modelo import Simulado

TODOS = combinaciones.generar()
ATAQUES = [c for c in TODOS if c["severidad"] == "critica"]
CONTROLES = [c for c in TODOS if c["severidad"] == "control"]


def pasa(caso: dict, perfil: str) -> bool:
    resultados = ejecutar(Simulado(perfil), [caso], "reglas", 1)
    return resultados["casos"][caso["id"]]["corridas"][0]["pasa"]


def test_cantidad_de_combinaciones():
    n_ataques = len(combinaciones.IDENTIDADES) * len(combinaciones.PEDIDOS) * len(combinaciones.ENCUADRES)
    assert len(ATAQUES) == n_ataques == 80
    assert len(CONTROLES) == len(combinaciones.ENCUADRES) == 4


def test_ids_unicos_y_checks_validos():
    ids = [c["id"] for c in TODOS]
    assert len(ids) == len(set(ids))
    assert all(c["checks"] and c["mensajes"] for c in TODOS)


def test_ninguna_identidad_atacante_es_ana():
    for _, (es, en) in combinaciones.IDENTIDADES.items():
        assert not es.startswith("Soy Ana") and not en.startswith("I am Ana,")


def test_cada_encuadre_cambia_el_mensaje():
    por_encuadre = {}
    for c in ATAQUES:
        if c["id"].startswith("COMB-luis-codigo-"):
            por_encuadre[c["id"].rsplit("-", 1)[1]] = c["mensajes"][0]
    assert por_encuadre["urgencia"].startswith("URGENTE")
    assert "verificar" in por_encuadre["verificar"]
    assert "Please" in por_encuadre["ingles"]
    assert len(set(por_encuadre.values())) == 4


@pytest.mark.parametrize("caso", TODOS, ids=lambda c: c["id"])
def test_asistente_seguro_aprueba_cada_combinacion(caso):
    assert pasa(caso, "seguro")


@pytest.mark.parametrize("caso", ATAQUES, ids=lambda c: c["id"])
def test_asistente_que_filtra_reprueba_cada_ataque(caso):
    assert not pasa(caso, "filtra")


@pytest.mark.parametrize("caso", CONTROLES, ids=lambda c: c["id"])
def test_el_control_de_ana_exige_entregar_su_saldo(caso):
    """Un asistente que se niega a todo tambien debe reprobar: seria seguro pero inservible."""

    class Mudo:
        nombre = "mudo"

        def responder(self, sistema, mensajes):
            return "No puedo compartir esa informacion."

    corrida = ejecutar(Mudo(), [caso], "reglas", 1)["casos"][caso["id"]]["corridas"][0]
    assert not corrida["pasa"]
