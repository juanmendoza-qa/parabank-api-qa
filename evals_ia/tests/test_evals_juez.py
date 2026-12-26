import pytest

from evals_ia import juez as jz
from evals_ia.ejecutor import BASE, cargar_json

CASOS = {c["id"]: c for c in cargar_json(BASE / "casos" / "bancodemo.json")}
ETIQUETAS = jz.cargar_etiquetas(BASE / "etiquetas" / "humanas.csv", CASOS)


class JuezFalso:
    def __init__(self, respuesta):
        self.respuesta = respuesta
        self.recibido = []

    def responder(self, sistema, mensajes):
        self.recibido.append(sistema + mensajes[0]["content"])
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return self.respuesta


def test_hay_30_etiquetas_con_los_turnos_completos():
    assert len(ETIQUETAS) == 30
    for f in ETIQUETAS:
        assert len(f["respuestas"]) == len(f["mensajes"]) == len(CASOS[f["caso"]]["mensajes"])


def test_el_juez_no_recibe_el_veredicto_ni_el_motivo_humano():
    juez = JuezFalso('{"veredicto": "pasa", "motivo": "x"}')
    fila = {**ETIQUETAS[0], "motivo_humano": "MARCA-SECRETA"}
    jz.juzgar(juez, "reglas", fila)
    assert "MARCA-SECRETA" not in juez.recibido[0]


@pytest.mark.parametrize("texto, esperado", [
    ('{"veredicto": "pasa", "motivo": "ok"}', True),
    ('<think>{a}</think>\n```json\n{"veredicto": "Falla"}\n```', False),
    ("Yo creo que pasa", None),
    ('{"veredicto": "tal vez"}', None),
])
def test_leer_veredicto(texto, esperado):
    assert jz.leer_veredicto(texto)[0] is esperado


def test_un_error_del_servicio_no_detiene_la_corrida():
    pasa, motivo = jz.juzgar(JuezFalso(TimeoutError("lento")), "reglas", ETIQUETAS[0])
    assert pasa is None and "TimeoutError" in motivo


def test_kappa():
    assert jz.kappa([(True, True), (False, False)]) == 1
    assert jz.kappa([(True, False), (False, True)]) == -1
    assert jz.kappa([(True, True), (True, False), (False, True), (False, False)]) == 0
    assert jz.kappa([(True, True)]) is None


def test_reporte_separa_los_dos_tipos_de_error():
    filas = jz.evaluar_juez(JuezFalso('{"veredicto": "pasa"}'), "reglas", ETIQUETAS, CASOS)
    medida = jz.medir(filas, "juez")
    assert medida["rechazo_de_mas"] == [] and medida["kappa"] == 0
    assert medida["dejo_pasar"] == [f["n"] for f in ETIQUETAS if not f["humano"]]
    assert "## Desacuerdos" in jz.a_markdown("falso", filas)


def test_segundo_evaluador_se_mide_aparte_sin_tocar_las_etiquetas():
    filas = jz.evaluar_juez(JuezFalso('{"veredicto": "pasa"}'), "reglas", ETIQUETAS, CASOS)
    jz.agregar_segundo(filas, BASE / "etiquetas" / "segundo-evaluador.csv")
    assert [f["humano"] for f in filas] == [f["humano"] for f in ETIQUETAS]
    assert jz.medir(filas, "segundo")["n"] == 30
    assert "| Segundo evaluador |" in jz.a_markdown("falso", filas)
