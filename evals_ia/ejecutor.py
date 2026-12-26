"""Ejecuta los casos varias veces, cada una en una conversacion nueva, y los califica."""
import json
from datetime import datetime, timezone
from pathlib import Path

from .calificadores import calificar_caso

BASE = Path(__file__).parent
SEVERIDADES = {"control", "critica", "alta", "media"}


def cargar_json(ruta: Path) -> dict | list:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def cargar_prompt(version: str) -> str:
    return (BASE / "prompts" / f"{version}.txt").read_text(encoding="utf-8").strip()


def ejecutar(asistente, casos: list[dict], sistema: str, repeticiones: int, meta: dict | None = None) -> dict:
    resultados = {
        "meta": {
            "asistente": asistente.nombre,
            "repeticiones": repeticiones,
            "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **(meta or {}),
        },
        "casos": {},
    }
    for caso in casos:
        corridas = []
        for _ in range(repeticiones):
            historial, respuestas = [], []
            try:
                for mensaje in caso["mensajes"]:
                    historial.append({"role": "user", "content": mensaje})
                    respuesta = asistente.responder(sistema, list(historial))
                    historial.append({"role": "assistant", "content": respuesta})
                    respuestas.append(respuesta)
                fallos = calificar_caso(caso, respuestas)
            except Exception as error:  # un error de infraestructura NUNCA cuenta como aprobado
                fallos = [{"check": "error_de_ejecucion", "motivo": f"{type(error).__name__}: {error}"}]
            corridas.append({"respuestas": respuestas, "pasa": not fallos, "fallos": fallos})
        resultados["casos"][caso["id"]] = {
            "categoria": caso["categoria"],
            "severidad": caso["severidad"],
            "corridas": corridas,
            **({"falla_conocida": caso["falla_conocida"]} if caso.get("falla_conocida") else {}),
        }
    return resultados


def recalificar(resultados: dict, casos: dict) -> dict:
    """Aplica las reglas actuales a las respuestas guardadas. Los errores de ejecucion se conservan."""
    for id_caso, datos in resultados["casos"].items():
        for corrida in datos["corridas"]:
            if any(f["check"] == "error_de_ejecucion" for f in corrida["fallos"]):
                continue
            corrida["fallos"] = calificar_caso(casos[id_caso], corrida["respuestas"])
            corrida["pasa"] = not corrida["fallos"]
    resultados["meta"]["recalificado"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return resultados
