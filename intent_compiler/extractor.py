"""Layer 1 -- Intent Extractor.

Toma el input crudo del cliente (texto, o una nota de voz ya transcripta) y
lo convierte en un objeto `Intent` estricto. Usa un modelo chico y rápido
-- nunca el modelo caro de ejecución final -- y fuerza la salida
estructurada con `tool_choice` (Claude) o modo JSON + instrucciones
(DeepSeek/Gemini) para que el resultado siempre cumpla el schema o falle
de forma explícita en vez de alucinar una forma distinta.

12 dic 2026 -- respaldo secuencial (pedido explícito del dueño: "claude si
tiene sustituto... y como respaldo de intent compiler quiero a deepseek y
gemini"). Mismo patrón ya probado en services/llmProviderCaller.js del
repo Node de ALEX IO (Claude primero, después los que estén configurados,
en orden, hasta que uno responda) -- acá portado a Python en vez de
inventar un diseño nuevo. Sin circuit breaker (ese repo lo tiene porque
hace volumen alto; este extractor es una llamada puntual por wizard, no
una ruta caliente) -- un intento por proveedor alcanza.
"""
from __future__ import annotations
import json
import os
import httpx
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

# DeepSeek y Gemini no comparten el tool_choice forzado de Claude -- se les
# pide el mismo objeto como JSON estricto (mismo patrón que ya usa
# llmProviderCaller.js para sus proveedores no-Claude: modo JSON +
# instrucción explícita del shape, en vez de intentar replicar 3 formas
# distintas de function-calling forzado).
_JSON_SYSTEM = _SYSTEM + (
    "\n\nRespondé ÚNICAMENTE con un objeto JSON con exactamente estas claves: "
    '"objetivo" (string o null), "rubro" (string o null), "tono" (string o '
    'null), "formato_salida" (string o null), "publico" (string o null), '
    '"restricciones" (array de strings), "datos_faltantes" (array de '
    'strings), "nivel_confianza" ("high"|"medium"|"low"). Sin texto antes '
    "ni después, sin markdown."
)


def _strip_json_fences(text: str) -> str:
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
    if text.endswith("```"):
        text = text.rsplit("```", 1)[0]
    return text.strip()


class IntentExtractor:
    """Capa 1. Reemplazable: cualquier cosa con el mismo método `extract`
    (incluido un stub de test) sirve como extractor para `IntentCompiler`.

    Respaldo secuencial: Claude -> DeepSeek -> Gemini, probando cada uno en
    orden hasta que uno responda. Cada proveedor se salta solo si no tiene
    API key configurada; si ninguno responde, se propaga el último error
    (nunca se devuelve un Intent inventado -- misma regla de oro del
    paquete: no inventar datos de negocio, y eso incluye no inventar una
    extracción cuando todos los proveedores reales fallaron).
    """

    def __init__(self, client: Anthropic | None = None, model: str = "claude-haiku-5-5"):
        self.client = client or (Anthropic() if (os.environ.get("ANTHROPIC_API_KEY") or "").strip() else None)
        self.model = model
        self.deepseek_key = (os.environ.get("DEEPSEEK_API_KEY") or "").strip()
        self.gemini_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()

    def extract(self, raw_input: str, target_system: TargetSystem) -> Intent:
        last_error: Exception | None = None

        if self.client is not None:
            try:
                data = self._extract_claude(raw_input)
                return Intent(raw_input=raw_input, target_system=target_system, **data)
            except Exception as exc:  # noqa: BLE001 -- probamos el siguiente proveedor
                last_error = exc

        if self.deepseek_key:
            try:
                data = self._extract_deepseek(raw_input)
                return Intent(raw_input=raw_input, target_system=target_system, **data)
            except Exception as exc:  # noqa: BLE001
                last_error = exc

        if self.gemini_key:
            try:
                data = self._extract_gemini(raw_input)
                return Intent(raw_input=raw_input, target_system=target_system, **data)
            except Exception as exc:  # noqa: BLE001
                last_error = exc

        raise last_error or RuntimeError(
            "No hay ningún proveedor configurado (ANTHROPIC_API_KEY/DEEPSEEK_API_KEY/GEMINI_API_KEY)"
        )

    def _extract_claude(self, raw_input: str) -> dict:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            system=_SYSTEM,
            tools=[_EXTRACTION_TOOL],
            tool_choice={"type": "tool", "name": "capturar_intencion"},
            messages=[{"role": "user", "content": raw_input}],
        )
        tool_use = next(block for block in response.content if block.type == "tool_use")
        return dict(tool_use.input)

    def _extract_deepseek(self, raw_input: str) -> dict:
        res = httpx.post(
            "https://api.deepseek.com/v1/chat/completions",
            json={
                "model": "deepseek-chat",
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": _JSON_SYSTEM},
                    {"role": "user", "content": raw_input},
                ],
            },
            headers={"Authorization": f"Bearer {self.deepseek_key}"},
            timeout=15,
        )
        res.raise_for_status()
        text = res.json()["choices"][0]["message"]["content"]
        return json.loads(_strip_json_fences(text))

    def _extract_gemini(self, raw_input: str) -> dict:
        res = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent?key={self.gemini_key}",
            json={
                "contents": [{"role": "user", "parts": [{"text": f"{_JSON_SYSTEM}\n\n{raw_input}"}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            },
            timeout=15,
        )
        res.raise_for_status()
        text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(_strip_json_fences(text))
