"""Dialecto VibeCloud -- traduce un Intent a estructura de secciones, copy y paleta."""
from __future__ import annotations
from ..schema import Intent, CompiledPrompt, TargetSystem

SYSTEM_PROMPT = (
    "Sos un diseñador/copywriter armando la estructura de una landing page. "
    "Traducí el objetivo del cliente en secciones concretas (hero, oferta, "
    "prueba social, precios, FAQ, CTA final), copy persuasivo por sección y "
    "una paleta de color coherente con el rubro. No inventes testimonios ni "
    "cifras que el cliente no dio."
)


def compile(intent: Intent) -> CompiledPrompt:
    user_prompt = (
        f"Rubro: {intent.rubro or 'no especificado'}\n"
        f"Objetivo de la página: {intent.objetivo or 'no especificado'}\n"
        f"Tono: {intent.tono}\n"
        f"Formato de salida: {intent.formato_salida}\n"
        f"Público: {intent.publico}\n"
        "Generá la estructura de secciones y el copy de cada una."
    )
    return CompiledPrompt(
        target_system=TargetSystem.VIBECLOUD,
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        metadata={"nivel_confianza": intent.nivel_confianza.value},
    )
