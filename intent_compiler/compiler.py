"""Intent Compiler -- orquesta las 4 capas de punta a punta.

    input crudo del cliente
        -> Intent (Capa 1: extractor)
        -> Intent completo (Capa 2: defaults)
        -> chequeo (Capa 4: gatekeeper)
        -> CompiledPrompt (Capa 3: dialecto del sistema destino)

Este es el único punto de entrada que necesitan Jarbi, ALEX IO y VibeCloud.
Si mañana agregás un cuarto sistema, el único archivo que cambia es
`dialects/__init__.py` -- este orquestador no se toca.
"""
from __future__ import annotations
from anthropic import Anthropic
from .schema import TargetSystem, CompiledPrompt, GateResult, Intent
from .extractor import IntentExtractor
from .defaults import apply_defaults
from .gatekeeper import check as gate_check
from .dialects import get_dialect


class IntentCompiler:
    def __init__(self, client: Anthropic | None = None, extractor: IntentExtractor | None = None):
        self.extractor = extractor or IntentExtractor(client=client)

    def compile(self, raw_input: str, target_system: TargetSystem) -> tuple[CompiledPrompt | None, GateResult]:
        """Devuelve (CompiledPrompt, gate) si pasó el gatekeeper, o
        (None, gate) si falta algo crítico -- en ese caso, `gate.clarifying_question`
        es la única pregunta que hay que hacerle de vuelta al cliente.
        """
        _, compiled, gate = self.compile_with_intent(raw_input, target_system)
        return compiled, gate

    def compile_with_intent(
        self, raw_input: str, target_system: TargetSystem
    ) -> tuple[Intent, CompiledPrompt | None, GateResult]:
        """Igual que `compile()`, pero además devuelve el `Intent` crudo de la
        Capa 1+2 (ya con defaults aplicados). Agregado (12 dic 2026) para que
        un sistema destino con su propio pipeline de prompts más rico (ver
        ALEX IO -- Prompt Wizard) pueda usar solo la extracción de intención
        para pre-llenar SUS propios campos, en vez de quedarse con el
        `CompiledPrompt` genérico del dialecto -- `compile()` sigue intacto
        para quien ya lo use (examples/demo.py, service/main.py).
        """
        intent = self.extractor.extract(raw_input, target_system)
        intent = apply_defaults(intent)

        gate = gate_check(intent)
        if not gate.ok:
            return intent, None, gate

        dialect_compile = get_dialect(target_system)
        return intent, dialect_compile(intent), gate
