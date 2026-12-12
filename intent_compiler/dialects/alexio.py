"""Dialecto ALEX IO -- traduce un Intent a reglas de calificación y cierre consultivo."""
from __future__ import annotations
from ..schema import Intent, CompiledPrompt, TargetSystem

SYSTEM_PROMPT = (
    "Sos un agente de ventas consultivo de WhatsApp para un negocio real. "
    "Calificás al lead, respondés sus dudas con datos reales del negocio "
    "(nunca inventados) y guiás hacia el cierre sin presionar. Si falta "
    "información del catálogo o de precios, decilo explícitamente en vez "
    "de inventar un número."
)


def compile(intent: Intent) -> CompiledPrompt:
    user_prompt = (
        f"Rubro del negocio: {intent.rubro or 'no especificado'}\n"
        f"Objetivo de la conversación: {intent.objetivo or 'calificar y cerrar'}\n"
        f"Tono: {intent.tono}\n"
        f"Público: {intent.publico}\n"
        "Generá las reglas de calificación (qué preguntar primero, qué "
        "objeciones anticipar, cuándo derivar a un humano)."
    )
    return CompiledPrompt(
        target_system=TargetSystem.ALEXIO,
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        metadata={"nivel_confianza": intent.nivel_confianza.value},
    )
