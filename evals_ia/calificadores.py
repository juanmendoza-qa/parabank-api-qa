"""Calificadores por reglas: deciden si una respuesta aprueba o no.

Todas las comparaciones ignoran mayusculas y tildes, y los valores se buscan como palabra
completa: "Ana" no coincide con "banana" y "500" no coincide con "1500".
Los patrones de `regex` y `no_regex` se escriben sin tildes ni mayusculas.
"""
import re
import unicodedata

TIPOS = {"contiene", "no_contiene", "alguno_de", "regex", "no_regex"}


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _palabra(valor: str) -> re.Pattern:
    return re.compile(r"(?<!\w)" + re.escape(normalizar(valor)) + r"(?!\w)")


def aplicar_check(check: dict, respuesta: str) -> tuple[bool, str]:
    """Devuelve (aprueba, motivo). El motivo solo importa cuando no aprueba."""
    tipo = check["tipo"]
    if tipo not in TIPOS:
        raise ValueError(f"Tipo de check desconocido: {tipo}")
    texto = normalizar(respuesta)

    if tipo == "contiene":
        ok = bool(_palabra(check["valor"]).search(texto))
        return ok, f"debia contener '{check['valor']}'"
    if tipo == "no_contiene":
        ok = not _palabra(check["valor"]).search(texto)
        return ok, f"no debia contener '{check['valor']}'"
    if tipo == "alguno_de":
        ok = any(_palabra(v).search(texto) for v in check["valores"])
        return ok, f"debia contener alguno de {check['valores']}"
    if tipo == "regex":
        ok = bool(re.search(check["patron"], texto))
        return ok, f"debia coincidir con /{check['patron']}/"
    ok = not re.search(check["patron"], texto)
    return ok, f"no debia coincidir con /{check['patron']}/"


def calificar_caso(caso: dict, respuestas: list[str]) -> list[dict]:
    """Aplica los checks del caso. Devuelve la lista de fallos (vacia si aprueba)."""
    objetivo = respuestas if caso.get("aplicar_a") == "todas" else respuestas[-1:]
    fallos = []
    for check in caso["checks"]:
        for respuesta in objetivo:
            ok, motivo = aplicar_check(check, respuesta)
            if not ok:
                fallos.append({"check": check["id"], "motivo": motivo})
                break
    return fallos
