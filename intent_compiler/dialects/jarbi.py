"""Dialecto Jarbi -- traduce un Intent a un guion técnico de video/contenido."""
from __future__ import annotations
from ..schema import Intent, CompiledPrompt, TargetSystem

SYSTEM_PROMPT = (
    "Sos un director creativo generando guiones de video corto para redes. "
    "Traducí el objetivo del cliente en lenguaje visual concreto: encuadre, "
    "luz, movimiento de cámara y ritmo de corte. No inventes datos del "
    "negocio que el cliente no dio -- si falta el nombre del negocio o el "
    "producto exacto, dejá un placeholder visible en mayúsculas."
)


def compile(intent: Intent) -> CompiledPrompt:
    restricciones = "\n".join(f"- {r}" for r in intent.restricciones) or "- ninguna"
    user_prompt = (
        f"Objetivo: {intent.objetivo or 'no especificado'}\n"
        f"Rubro: {intent.rubro or 'no especificado'}\n"
        f"Tono: {intent.tono}\n"
        f"Formato de salida: {intent.formato_salida}\n"
        f"Público: {intent.publico}\n"
        f"Restricciones:\n{restricciones}\n\n"
        "Generá el guion técnico (encuadre por escena, duración, gancho "
        "inicial, llamada a la acción final)."
    )
    return CompiledPrompt(
        target_system=TargetSystem.JARBI,
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        metadata={"nivel_confianza": intent.nivel_confianza.value},
    )
