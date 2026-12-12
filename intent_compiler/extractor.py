"""Layer 1 -- Intent Extractor.

Toma el input crudo del cliente (texto, o una nota de voz ya transcripta) y
lo convierte en un objeto `Intent` estricto. Usa un modelo chico y rápido
-- nunca el modelo caro de ejecución final -- y fuerza la salida
estructurada con `tool_choice` para que el resultado siempre cumpla el
schema o falle de forma explícita en vez de alucinar una forma distinta.
"""
from __future__ import annotations
from anthropic import Anthropic
from .schema import Intent, TargetSystem

_EXTRACTION_TOOL = {
    "name": "capturar_intencion",
    "description": "Captura la intención estructurada del cliente a partir de su mensaje.",
    "input_schema": {
        "type": "object",
        "properties": {
            "objetivo": {"type": ["string", "null"]},
            "rubro": {"type": ["string", "null"]},
            "tono": {"type": ["string", "null"]},
            "formato_salida": {"type": ["string", "null"]},
            "publico": {"type": ["string", "null"]},
            "restricciones": {"type": "array", "items": {"type": "string"}},
            "datos_faltantes": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Campos que no pudiste inferir con confianza",
            },
            "nivel_confianza": {"type": "string", "enum": ["high", "medium", "low"]},
        },
        "required": ["restricciones", "datos_faltantes", "nivel_confianza"],
    },
}

_SYSTEM = (
    "Sos el extractor de intención de un sistema que convierte pedidos de "
    "clientes en especificaciones ejecutables. No inventes datos que el "
    "cliente no dijo: si un campo no se puede inferir con confianza, "
    "dejalo null y agregalo a datos_faltantes. No ejecutes el pedido, "
    "solo extraelo."
)


class IntentExtractor:
    """Capa 1. Reemplazable: cualquier cosa con el mismo método `extract`
    (incluido un stub de test) sirve como extractor para `IntentCompiler`.
    """

    def __init__(self, client: Anthropic | None = None, model: str = "claude-haiku-5-5"):
        self.client = client or Anthropic()
        self.model = model

    def extract(self, raw_input: str, target_system: TargetSystem) -> Intent:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            system=_SYSTEM,
            tools=[_EXTRACTION_TOOL],
            tool_choice={"type": "tool", "name": "capturar_intencion"},
            messages=[{"role": "user", "content": raw_input}],
        )
        tool_use = next(block for block in response.content if block.type == "tool_use")
        data = dict(tool_use.input)
        return Intent(raw_input=raw_input, target_system=target_system, **data)
