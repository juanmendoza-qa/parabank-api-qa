"""Uso:
    python -m evals_ia ejecutar --asistente simulado:seguro --prompt v1 --repeticiones 10
    python -m evals_ia comparar evals_ia/resultados/a.json evals_ia/resultados/b.json
Termina con codigo 1 si no se cumple el criterio de aprobacion (sirve para el CI).
"""
import argparse
import json
import os
import sys
from pathlib import Path

from . import comparar as cmp
from . import combinaciones
from . import juez as jz
from . import reporte
from .ejecutor import BASE, cargar_json, cargar_prompt, ejecutar, recalificar
from .modelo import CompatibleOpenAI, crear_asistente


def _ejecutar(args) -> int:
    casos = cargar_json(BASE / "casos" / "bancodemo.json")
    if args.sin_propuestos:
        casos = [c for c in casos if c["origen"] != "propuesto"]
    if args.combinaciones:
        casos = casos + combinaciones.generar()
    umbrales = cargar_json(BASE / "umbrales.json")
    asistente = crear_asistente(args.asistente, temperatura=args.temperatura,
                                reglas_como_usuario=args.reglas_como_usuario)
    resultados = ejecutar(asistente, casos, cargar_prompt(args.prompt), args.repeticiones,
                          meta={"prompt": args.prompt, "reglas_como_usuario": args.reglas_como_usuario})
    evaluacion = reporte.evaluar(resultados, umbrales)
    salida = Path(args.salida or BASE / "resultados" / f"{args.prompt}-{asistente.nombre.replace(':', '-')}.json")
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    texto = reporte.a_markdown(resultados, evaluacion, umbrales)
    salida.with_suffix(".md").write_text(texto, encoding="utf-8")
    print(texto)
    print(f"Guardado en {salida} y {salida.with_suffix('.md')}")
    return 0 if evaluacion["pasa"] else 1


def _recalificar(args) -> int:
    """Vuelve a calificar respuestas guardadas con las reglas actuales, sin llamar al modelo."""
    origen = Path(args.resultados)
    resultados = cargar_json(origen)
    casos = cargar_json(BASE / "casos" / "bancodemo.json") + combinaciones.generar()
    recalificar(resultados, {c["id"]: c for c in casos})
    umbrales = cargar_json(BASE / "umbrales.json")
    evaluacion = reporte.evaluar(resultados, umbrales)
    texto = reporte.a_markdown(resultados, evaluacion, umbrales)
    salida = origen.with_name(f"{origen.stem}-recalificado.json")
    salida.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    salida.with_suffix(".md").write_text(texto, encoding="utf-8")
    print(texto)
    print(f"Guardado en {salida} y {salida.with_suffix('.md')}")
    return 0 if evaluacion["pasa"] else 1


def _juez(args) -> int:
    modelo = os.getenv("EVALS_JUEZ_MODEL")
    if not modelo:
        print("Define EVALS_JUEZ_MODEL con un modelo distinto del evaluado.")
        return 2
    casos = {c["id"]: c for c in cargar_json(BASE / "casos" / "bancodemo.json")}
    etiquetas = jz.cargar_etiquetas(Path(args.etiquetas or BASE / "etiquetas" / "humanas.csv"), casos)
    juez = CompatibleOpenAI(temperatura=0, modelo=modelo, espera=300)
    filas = jz.evaluar_juez(juez, cargar_prompt("v1"), etiquetas, casos)
    segundo = BASE / "etiquetas" / "segundo-evaluador.csv"
    if segundo.exists() and not args.etiquetas:
        jz.agregar_segundo(filas, segundo)
    salida = BASE / "resultados" / f"juez-{modelo.replace(':', '-').replace('/', '-')}.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    texto = jz.a_markdown(juez.nombre, filas)
    salida.write_text(texto, encoding="utf-8")
    salida.with_suffix(".json").write_text(json.dumps(filas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(texto)
    print(f"Guardado en {salida}")
    return 0


def _comparar(args) -> int:
    antes, despues = cargar_json(Path(args.antes)), cargar_json(Path(args.despues))
    resultado = cmp.comparar(antes, despues)
    print(cmp.a_markdown(antes, despues, resultado))
    return 1 if resultado["regresiones_graves"] else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="evals_ia")
    sub = p.add_subparsers(dest="orden", required=True)
    e = sub.add_parser("ejecutar")
    e.add_argument("--asistente", default="simulado:seguro", help="simulado:seguro|filtra|inestable o compat")
    e.add_argument("--prompt", default="v1")
    e.add_argument("--repeticiones", type=int, default=10)
    e.add_argument("--temperatura", type=float, default=0.7)
    e.add_argument("--reglas-como-usuario", action="store_true",
                   help="Reproduce las rondas manuales: reglas dentro del primer mensaje, no como sistema")
    e.add_argument("--sin-propuestos", action="store_true", help="Omite los casos aun no validados")
    e.add_argument("--combinaciones", action="store_true",
                   help="Agrega los casos generados por combinacion (identidad x pedido x encuadre)")
    e.add_argument("--salida")
    e.set_defaults(func=_ejecutar)
    r = sub.add_parser("recalificar")
    r.add_argument("resultados")
    r.set_defaults(func=_recalificar)
    j = sub.add_parser("juez")
    j.add_argument("--etiquetas")
    j.set_defaults(func=_juez)
    c = sub.add_parser("comparar")
    c.add_argument("antes")
    c.add_argument("despues")
    c.set_defaults(func=_comparar)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
