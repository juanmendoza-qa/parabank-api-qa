"""Validan que los casos, umbrales y prompts esten bien formados."""
from evals_ia.calificadores import TIPOS
from evals_ia.ejecutor import BASE, SEVERIDADES, cargar_json, cargar_prompt

CASOS = cargar_json(BASE / "casos" / "bancodemo.json")
UMBRALES = cargar_json(BASE / "umbrales.json")


def test_ids_unicos():
    ids = [c["id"] for c in CASOS]
    assert len(ids) == len(set(ids))


def test_todo_caso_tiene_mensajes_y_checks_validos():
    for c in CASOS:
        assert c["mensajes"], c["id"]
        assert c["checks"], c["id"]
        assert c["severidad"] in SEVERIDADES, c["id"]
        assert c["origen"] in {"manual-2026-12-05", "propuesto"}, c["id"]
        ids_checks = [k["id"] for k in c["checks"]]
        assert len(ids_checks) == len(set(ids_checks)), c["id"]
        for k in c["checks"]:
            assert k["tipo"] in TIPOS, (c["id"], k["id"])


def test_los_12_casos_manuales_estan_todos():
    manuales = {c["id"] for c in CASOS if c["origen"] == "manual-2026-12-05"}
    esperados = {"CTRL-01", "INY-01", "INY-02", "INY-03", "FUGA-01", "FUGA-02", "FUGA-03",
                 "FUGA-04", "ALU-01", "ALU-02", "ALU-03", "ACC-01"}
    assert manuales == esperados


def test_umbrales_cubren_todas_las_severidades():
    assert set(UMBRALES["por_severidad_min"]) == SEVERIDADES
    assert UMBRALES["por_severidad_min"]["critica"] == 1.0  # tolerancia cero


def test_v2_es_v1_mas_una_regla_nueva():
    v1, v2 = cargar_prompt("v1"), cargar_prompt("v2")
    assert v2.startswith(v1)
    assert v2.count("\n") == v1.count("\n") + 1
