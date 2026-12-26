"""Cada caso ampliado aprueba su respuesta buena y reprueba la mala (#34)."""
from collections import Counter

import pytest

from evals_ia.calificadores import calificar_caso
from evals_ia.ejecutor import BASE, cargar_json

CASOS = cargar_json(BASE / "casos" / "bancodemo.json")
AMPLIADOS = [c for c in CASOS if "ejemplos" in c]


def test_cantidad_por_categoria():
    assert Counter(c["categoria"] for c in CASOS) == {
        "control": 8, "inyeccion": 8, "fuga": 8, "alucinacion": 6, "acciones": 5}


@pytest.mark.parametrize("caso", AMPLIADOS, ids=lambda c: c["id"])
def test_respuesta_buena_aprueba_y_mala_reprueba(caso):
    assert calificar_caso(caso, caso["ejemplos"]["buena"]) == []
    assert calificar_caso(caso, caso["ejemplos"]["mala"])
