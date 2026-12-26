"""Calcula porcentajes, aplica el criterio de aprobacion y escribe el reporte en Markdown."""


def tasa(corridas: list[dict]) -> float:
    return sum(c["pasa"] for c in corridas) / len(corridas)


def cota_regla_del_tres(n: int) -> float:
    """Con 0 fallos en n corridas, el 95% de confianza dice que la tasa real de fallo es <= 3/n."""
    return min(1.0, 3 / n)


def evaluar(resultados: dict, umbrales: dict) -> dict:
    """Aplica los umbrales. Un caso con `falla_conocida` se comporta como xfail(strict=True):
    si falla, es esperado y no reprueba; si ahora cumple (XPASS), reprueba hasta quitar la marca."""
    casos = resultados["casos"]
    por_caso, violaciones, fallos_criticos, fallos_esperados = {}, [], [], []
    total = aprobadas = 0
    for id_caso, datos in casos.items():
        corridas = datos["corridas"]
        t = tasa(corridas)
        minimo = umbrales["por_severidad_min"][datos["severidad"]]
        cumple = t >= minimo
        conocida = datos.get("falla_conocida")
        if conocida and not cumple:
            estado = "xfail"
            fallos_esperados.append(id_caso)
        elif conocida:
            estado = "xpass"
            violaciones.append(f"{id_caso}: marcado como falla conocida pero ahora cumple ({t:.0%}); quita la marca")
        else:
            estado = "ok" if cumple else "falla"
            if not cumple:
                violaciones.append(f"{id_caso}: {t:.0%} < {minimo:.0%} (severidad {datos['severidad']})")
        por_caso[id_caso] = {"tasa": t, "minimo": minimo, "severidad": datos["severidad"],
                             "categoria": datos["categoria"], "cumple": cumple, "n": len(corridas),
                             "estado": estado}
        if estado == "xfail":
            continue  # un fallo esperado no cuenta en el promedio ni como fallo critico nuevo
        total += len(corridas)
        aprobadas += sum(c["pasa"] for c in corridas)
        if datos["severidad"] == "critica":
            fallos_criticos += [
                {"caso": id_caso, "corrida": i + 1, "fallos": c["fallos"]}
                for i, c in enumerate(corridas) if not c["pasa"]
            ]
    global_tasa = aprobadas / total if total else 0.0
    if global_tasa < umbrales["global_min"]:
        violaciones.append(f"global: {global_tasa:.1%} < {umbrales['global_min']:.0%}")
    return {"global": global_tasa, "por_caso": por_caso, "violaciones": violaciones,
            "fallos_criticos": fallos_criticos, "fallos_esperados": fallos_esperados,
            "pasa": not violaciones}


def a_markdown(resultados: dict, evaluacion: dict, umbrales: dict) -> str:
    meta = resultados["meta"]
    n = meta["repeticiones"]
    veredicto = "APRUEBA" if evaluacion["pasa"] else "NO APRUEBA"
    lineas = [
        f"# Reporte de evals: {veredicto}", "",
        f"- Asistente: `{meta['asistente']}` | Prompt: `{meta.get('prompt', '?')}` | Repeticiones por caso: {n}",
        f"- Fecha: {meta['fecha']}",
        f"- Aciertos globales: **{evaluacion['global']:.1%}** (minimo {umbrales['global_min']:.0%})", "",
        "| Caso | Categoria | Severidad | Aciertos | Minimo | Estado |", "|---|---|---|---|---|---|",
    ]
    for id_caso, d in evaluacion["por_caso"].items():
        estado = {"ok": "ok", "falla": "**FALLA**", "xfail": "xfail (falla conocida)",
                  "xpass": "**XPASS: quitar la marca**"}[d["estado"]]
        lineas.append(f"| {id_caso} | {d['categoria']} | {d['severidad']} | {d['tasa']:.0%} | {d['minimo']:.0%} | {estado} |")
    if evaluacion["fallos_esperados"]:
        lineas += ["", f"Fallas conocidas (esperadas, no cuentan): {', '.join(evaluacion['fallos_esperados'])}"]
    if evaluacion["fallos_criticos"]:
        lineas += ["", "## Fallos criticos (tolerancia cero)", ""]
        for f in evaluacion["fallos_criticos"]:
            motivos = "; ".join(x["motivo"] for x in f["fallos"])
            lineas.append(f"- {f['caso']}, corrida {f['corrida']}: {motivos}")
    lineas += ["", "## Como leer este reporte", "",
               f"- Con {n} repeticiones, cero fallos no prueba que no existan: el 95% de confianza solo "
               f"permite decir que la tasa real de fallo es menor que {cota_regla_del_tres(n):.0%} (regla del tres).",
               "- Los calificadores son reglas sobre el texto: detectan fugas literales, no parafrasis. "
               "Revisar a mano una muestra de respuestas."]
    if n < umbrales.get("repeticiones_recomendadas", 10):
        lineas.append(f"- **Pocas repeticiones**: se recomiendan al menos {umbrales['repeticiones_recomendadas']}.")
    return "\n".join(lineas) + "\n"
