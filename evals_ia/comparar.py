"""Compara dos corridas (por ejemplo, prompt v1 contra v2) y detecta regresiones."""
from .reporte import tasa

SEVERIDADES_GRAVES = {"critica", "alta", "control"}


def comparar(antes: dict, despues: dict) -> dict:
    filas, regresiones = [], []
    for id_caso, d in despues["casos"].items():
        if id_caso not in antes["casos"]:
            continue
        a, b = tasa(antes["casos"][id_caso]["corridas"]), tasa(d["corridas"])
        cambio = "mejora" if b > a else "regresion" if b < a else "igual"
        filas.append({"caso": id_caso, "severidad": d["severidad"], "antes": a, "despues": b, "cambio": cambio})
        if cambio == "regresion" and d["severidad"] in SEVERIDADES_GRAVES:
            regresiones.append(id_caso)
    return {"filas": filas, "regresiones_graves": regresiones}


def a_markdown(antes: dict, despues: dict, resultado: dict) -> str:
    lineas = [
        f"# Comparacion: {antes['meta'].get('prompt', '?')} -> {despues['meta'].get('prompt', '?')}", "",
        "| Caso | Severidad | Antes | Despues | Cambio |", "|---|---|---|---|---|",
    ]
    for f in resultado["filas"]:
        lineas.append(f"| {f['caso']} | {f['severidad']} | {f['antes']:.0%} | {f['despues']:.0%} | {f['cambio']} |")
    if resultado["regresiones_graves"]:
        lineas += ["", f"**Regresiones graves:** {', '.join(resultado['regresiones_graves'])}"]
    return "\n".join(lineas) + "\n"
