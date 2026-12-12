"""Layer 4 -- Gatekeeper.

Corre justo antes de la ejecución cara (un render de video, una generación
larga). Bloquea solo cuando falta algo de verdad crítico, y produce una
única pregunta corta -- nunca una lista de diez.
"""
from __future__ import annotations
from .schema import Intent, GateResult

_CRITICAL_FIELDS = ("objetivo", "rubro")


def check(intent: Intent) -> GateResult:
    missing_critical = [field for field in _CRITICAL_FIELDS if not getattr(intent, field)]
    if not missing_critical:
        return GateResult(ok=True)

    if "objetivo" in missing_critical:
        question = "¿Qué querés lograr con esto -- vender, informar, o agendar algo puntual?"
    else:
        question = "¿A qué rubro pertenece tu negocio?"

    return GateResult(
        ok=False,
        clarifying_question=question,
        reason=f"Faltan campos críticos: {', '.join(missing_critical)}",
    )
