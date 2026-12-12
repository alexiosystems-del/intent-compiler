"""Tests del microservicio HTTP -- sin llamadas reales a la API de Anthropic.

Reemplaza `_compiler.extractor` por un stub determinístico (mismo patrón que
ya usa test_compiler.py para el resto del paquete: lo único que necesita la
API real es IntentExtractor.extract, así que se reemplaza por completo).
"""
from fastapi.testclient import TestClient

from service import main as service_main
from intent_compiler.schema import Intent, TargetSystem, ConfidenceLevel


class _StubExtractor:
    def __init__(self, intent: Intent):
        self._intent = intent

    def extract(self, raw_input: str, target_system: TargetSystem) -> Intent:
        return self._intent


def _client_with_stub(intent: Intent) -> TestClient:
    service_main._compiler.extractor = _StubExtractor(intent)
    return TestClient(service_main.app)


def test_health():
    client = TestClient(service_main.app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}


def test_compile_ok_returns_prompts():
    intent = Intent(
        raw_input="haceme un video de mi taller",
        target_system=TargetSystem.JARBI,
        objetivo="vender servicios del taller",
        rubro="taller mecánico",
        nivel_confianza=ConfidenceLevel.MEDIUM,
    )
    client = _client_with_stub(intent)
    resp = client.post("/v1/compile", json={"raw_input": "haceme un video de mi taller", "target_system": "jarbi"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert body["system_prompt"]
    assert "taller mecánico" in body["user_prompt"]


def test_compile_ok_also_returns_raw_intent():
    """12 dic 2026: un sistema destino con su propio pipeline de prompts
    (ALEX IO -- Prompt Wizard) necesita los campos crudos, no solo el
    CompiledPrompt genérico del dialecto -- ver compiler.py#compile_with_intent."""
    intent = Intent(
        raw_input="vendo repuestos de auto, quiero cerrar ventas por whatsapp",
        target_system=TargetSystem.ALEXIO,
        objetivo="cerrar ventas",
        rubro="repuestos de auto",
        tono="cercano",
        nivel_confianza=ConfidenceLevel.HIGH,
    )
    client = _client_with_stub(intent)
    resp = client.post("/v1/compile", json={"raw_input": "vendo repuestos de auto, quiero cerrar ventas por whatsapp", "target_system": "alexio"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert body["intent"]["rubro"] == "repuestos de auto"
    assert body["intent"]["objetivo"] == "cerrar ventas"
    assert body["intent"]["tono"] == "cercano"


def test_compile_blocked_returns_clarifying_question():
    intent = Intent(
        raw_input="haceme algo",
        target_system=TargetSystem.ALEXIO,
        objetivo=None,
        rubro=None,
        nivel_confianza=ConfidenceLevel.LOW,
    )
    client = _client_with_stub(intent)
    resp = client.post("/v1/compile", json={"raw_input": "haceme algo", "target_system": "alexio"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is False
    assert body["clarifying_question"]
    # 12 dic 2026: incluso bloqueado, el intent parcial viaja -- el sistema
    # destino lo puede mostrar como "esto entendimos hasta ahora" en vez de
    # descartarlo por completo mientras pide el dato que falta.
    assert body["intent"] is not None


def test_compile_rejects_unknown_target_system():
    client = TestClient(service_main.app)
    resp = client.post("/v1/compile", json={"raw_input": "x", "target_system": "sistema_inexistente"})
    assert resp.status_code == 422


def test_auth_rejected_when_key_configured(monkeypatch):
    monkeypatch.setattr(service_main, "SERVICE_KEY", "secreto123")
    client = TestClient(service_main.app)
    resp = client.post("/v1/compile", json={"raw_input": "x", "target_system": "jarbi"})
    assert resp.status_code == 401


def test_auth_accepted_with_correct_bearer(monkeypatch):
    intent = Intent(
        raw_input="x",
        target_system=TargetSystem.JARBI,
        objetivo="vender",
        rubro="taller",
        nivel_confianza=ConfidenceLevel.MEDIUM,
    )
    monkeypatch.setattr(service_main, "SERVICE_KEY", "secreto123")
    service_main._compiler.extractor = _StubExtractor(intent)
    client = TestClient(service_main.app)
    resp = client.post(
        "/v1/compile",
        json={"raw_input": "x", "target_system": "jarbi"},
        headers={"Authorization": "Bearer secreto123"},
    )
    assert resp.status_code == 200
