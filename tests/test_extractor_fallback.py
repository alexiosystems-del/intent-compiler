"""12 dic 2026 -- respaldo secuencial del extractor (Capa 1): Claude ->
DeepSeek -> Gemini. Mismo patrón ya probado en services/llmProviderCaller.js
del repo Node de ALEX IO, portado a Python. Todo mockeado -- sin llamadas
reales a ninguna API.
"""
import json
import pytest
from intent_compiler.extractor import IntentExtractor
from intent_compiler.schema import TargetSystem


class _FakeToolUseBlock:
    type = "tool_use"

    def __init__(self, input_data):
        self.input = input_data


class _FakeAnthropicResponse:
    def __init__(self, input_data):
        self.content = [_FakeToolUseBlock(input_data)]


class _FakeMessages:
    def __init__(self, result=None, error=None):
        self._result = result
        self._error = error

    def create(self, **kwargs):
        if self._error:
            raise self._error
        return _FakeAnthropicResponse(self._result)


class _FakeAnthropicClient:
    def __init__(self, result=None, error=None):
        self.messages = _FakeMessages(result, error)


_VALID_FIELDS = {
    "objetivo": "vender", "rubro": "taller", "tono": "cercano",
    "formato_salida": None, "publico": None,
    "restricciones": [], "datos_faltantes": [], "nivel_confianza": "high",
}


def test_claude_ok_no_fallback_needed(monkeypatch):
    extractor = IntentExtractor(client=_FakeAnthropicClient(result=_VALID_FIELDS))
    intent = extractor.extract("tengo un taller", TargetSystem.ALEXIO)
    assert intent.rubro == "taller"


def test_claude_fails_falls_back_to_deepseek(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "fake-key")

    class _FakeDeepSeekResponse:
        status_code = 200
        def raise_for_status(self): pass
        def json(self):
            return {"choices": [{"message": {"content": json.dumps(_VALID_FIELDS)}}]}

    def fake_post(url, **kwargs):
        assert "deepseek" in url
        return _FakeDeepSeekResponse()

    import intent_compiler.extractor as extractor_mod
    monkeypatch.setattr(extractor_mod.httpx, "post", fake_post)

    extractor = IntentExtractor(client=_FakeAnthropicClient(error=RuntimeError("Claude caído")))
    intent = extractor.extract("tengo un taller", TargetSystem.ALEXIO)
    assert intent.rubro == "taller"


def test_claude_and_deepseek_fail_falls_back_to_gemini(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "fake-key")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")

    class _FakeResponse:
        status_code = 200
        def raise_for_status(self): pass
        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": json.dumps(_VALID_FIELDS)}]}}]}

    def fake_post(url, **kwargs):
        if "deepseek" in url:
            raise RuntimeError("DeepSeek caído")
        assert "generativelanguage" in url
        return _FakeResponse()

    import intent_compiler.extractor as extractor_mod
    monkeypatch.setattr(extractor_mod.httpx, "post", fake_post)

    extractor = IntentExtractor(client=_FakeAnthropicClient(error=RuntimeError("Claude caído")))
    intent = extractor.extract("tengo un taller", TargetSystem.ALEXIO)
    assert intent.rubro == "taller"


def test_all_providers_fail_raises_last_error(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "fake-key")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")

    def fake_post(url, **kwargs):
        raise RuntimeError(f"caído: {url}")

    import intent_compiler.extractor as extractor_mod
    monkeypatch.setattr(extractor_mod.httpx, "post", fake_post)

    extractor = IntentExtractor(client=_FakeAnthropicClient(error=RuntimeError("Claude caído")))
    with pytest.raises(RuntimeError):
        extractor.extract("tengo un taller", TargetSystem.ALEXIO)


def test_providers_without_key_are_skipped_not_called(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    def fake_post(url, **kwargs):
        raise AssertionError("no debería llamar a ningún proveedor sin key configurada")

    import intent_compiler.extractor as extractor_mod
    monkeypatch.setattr(extractor_mod.httpx, "post", fake_post)

    extractor = IntentExtractor(client=_FakeAnthropicClient(error=RuntimeError("Claude caído")))
    with pytest.raises(RuntimeError, match="Claude caído"):
        extractor.extract("tengo un taller", TargetSystem.ALEXIO)
