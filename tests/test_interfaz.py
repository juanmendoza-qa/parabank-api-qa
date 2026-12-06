"""Pruebas de la interfaz web de ParaBank con Playwright (solo contra un entorno local)."""
import pytest

pytest.importorskip("playwright", reason="Playwright no esta instalado")
from playwright.sync_api import expect  # noqa: E402

from conftest import BASE  # noqa: E402

WEB = BASE.removesuffix("/services/bank")
ISSUES = "https://github.com/juanmendoza-qa/parabank-api-qa/issues"


def defecto(numero, resumen):
    return pytest.mark.xfail(
        reason=f"{resumen}: {ISSUES}/{numero}", raises=AssertionError, strict=True
    )


def iniciar_sesion(page, usuario="john", clave="demo"):
    page.goto(f"{WEB}/index.htm")
    page.locator("#loginPanel input[name=username]").fill(usuario)
    page.locator("#loginPanel input[name=password]").fill(clave)
    page.locator("#loginPanel input[type=submit]").click()


def test_login_valido_muestra_resumen_de_cuentas(page):
    iniciar_sesion(page)

    expect(page.get_by_role("heading", name="Accounts Overview")).to_be_visible()
    expect(page.get_by_role("link", name="Log Out")).to_be_visible()
    expect(page.locator("#accountTable tbody tr").first).to_be_visible()


def test_login_con_clave_incorrecta_se_rechaza(page):
    iniciar_sesion(page, clave="incorrecta")

    expect(page.get_by_text("could not be verified")).to_be_visible()
    expect(page.get_by_role("link", name="Log Out")).to_have_count(0)


def test_pagina_protegida_sin_sesion_no_muestra_cuentas(page):
    page.goto(f"{WEB}/overview.htm")

    expect(page.locator("#accountTable")).to_have_count(0)


@defecto(21, "Pagina protegida sin sesion muestra error interno en vez de pedir login")
def test_pagina_protegida_sin_sesion_pide_login(page):
    page.goto(f"{WEB}/overview.htm")

    expect(page.get_by_text("You must be logged in")).to_be_visible(timeout=3000)


def test_cerrar_sesion_vuelve_al_login(page):
    iniciar_sesion(page)

    page.get_by_role("link", name="Log Out").click()

    expect(page.locator("#loginPanel")).to_be_visible()


def test_transferencia_desde_la_interfaz(page):
    iniciar_sesion(page)
    page.goto(f"{WEB}/transfer.htm")
    expect(page.locator("#toAccountId option")).not_to_have_count(0)
    expect(page.locator("#toAccountId option")).not_to_have_count(1)

    page.locator("#amount").fill("1")
    page.select_option("#toAccountId", index=1)
    page.get_by_role("button", name="Transfer").click()

    expect(page.get_by_role("heading", name="Transfer Complete!")).to_be_visible()
    expect(page.locator("#amountResult")).to_have_text("$1.00")
