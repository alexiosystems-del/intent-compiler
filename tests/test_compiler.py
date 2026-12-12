"""Tests que no llaman a la API real -- validan la lógica de defaults,
gatekeeper y dialectos de forma gratis y determinística. El único punto que
sí necesita la API real es IntentExtractor.extract, que queda fuera de
estos tests a propósito.
"""
from intent_compiler.schema import Intent, TargetSystem, ConfidenceLevel
from intent_compiler.defaults import apply_defaults
from intent_compiler.gatekeeper import check
from intent_compiler.dialects import get_dialect


def _bare_intent(target_system, **overrides):
    base = dict(
        raw_input="haceme un video vendiendo mi taller mecánico",
        target_system=target_system,
        objetivo="vender servicios del taller",
        rubro="taller mecánico",
        nivel_confianza=ConfidenceLevel.MEDIUM,
    )
    base.update(overrides)
    return Intent(**base)


def test_defaults_fill_missing_tone_and_format():
    intent = _bare_intent(TargetSystem.JARBI)
    completed = apply_defaults(intent)
    assert completed.tono
    assert completed.formato_salida
    assert "tono" not in completed.datos_faltantes


def test_defaults_never_overwrite_what_client_said():
    intent = _bare_intent(TargetSystem.JARBI, tono="urgente y agresivo")
    completed = apply_defaults(intent)
    assert completed.tono == "urgente y agresivo"


def test_gate_blocks_when_objetivo_missing():
    intent = _bare_intent(TargetSystem.ALEXIO, objetivo=None)
    gate = check(intent)
    assert not gate.ok
    assert gate.clarifying_question


def test_gate_passes_with_critical_fields_present():
    intent = apply_defaults(_bare_intent(TargetSystem.VIBECLOUD))
    gate = check(intent)
    assert gate.ok


def test_each_dialect_compiles_without_inventing_data():
    for target in (TargetSystem.JARBI, TargetSystem.ALEXIO, TargetSystem.VIBECLOUD):
        intent = apply_defaults(_bare_intent(target))
        compile_fn = get_dialect(target)
        compiled = compile_fn(intent)
        assert compiled.target_system == target
        assert intent.rubro in compiled.user_prompt


def test_unregistered_dialect_raises():
    import pytest
    with pytest.raises(ValueError):
        get_dialect("sistema_inexistente")


def test_compile_with_intent_stub_extractor_returns_all_three():
    """12 dic 2026 -- compile_with_intent() es lo que usa el servicio HTTP
    para poder devolverle el Intent crudo a un sistema destino (ALEX IO)
    sin perder el CompiledPrompt para quien solo necesite eso."""
    from intent_compiler.compiler import IntentCompiler

    class _StubExtractor:
        def extract(self, raw_input, target_system):
            return _bare_intent(target_system, tono="cercano")

    compiler = IntentCompiler(extractor=_StubExtractor())
    intent, compiled, gate = compiler.compile_with_intent("algo", TargetSystem.ALEXIO)

    assert gate.ok
    assert intent.rubro == "taller mecánico"
    assert compiled is not None
    assert compiled.target_system == TargetSystem.ALEXIO


def test_compile_still_works_unchanged_after_refactor():
    """compile() (el método viejo) sigue devolviendo (CompiledPrompt, gate) --
    no se le agregó el intent para no romper a examples/demo.py ni a nadie
    que ya lo use así."""
    from intent_compiler.compiler import IntentCompiler

    class _StubExtractor:
        def extract(self, raw_input, target_system):
            return _bare_intent(target_system)

    compiler = IntentCompiler(extractor=_StubExtractor())
    result = compiler.compile("algo", TargetSystem.JARBI)

    assert len(result) == 2
    compiled, gate = result
    assert gate.ok
    assert compiled.target_system == TargetSystem.JARBI
