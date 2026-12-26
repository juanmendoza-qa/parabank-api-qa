from evals_ia.modelo import CompatibleOpenAI


def test_espera_configurable_por_variable(monkeypatch):
    monkeypatch.setenv("EVALS_URL", "http://localhost:1/v1")
    monkeypatch.setenv("EVALS_MODEL", "m")
    monkeypatch.delenv("EVALS_ESPERA", raising=False)
    assert CompatibleOpenAI().espera == 60
    monkeypatch.setenv("EVALS_ESPERA", "300")
    assert CompatibleOpenAI().espera == 300
    assert CompatibleOpenAI(espera=10).espera == 10
