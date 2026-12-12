"""Layer 2 -- Completado de valores por defecto.

Python puro, sin llamadas a modelo. Rellena los huecos que la Capa 1 dejó
en None/vacío con presets ya probados para cada sistema destino, en vez de
devolverle al cliente más preguntas de las necesarias.
"""
from __future__ import annotations
from .schema import Intent, TargetSystem

_PRESETS: dict[TargetSystem, dict[str, str]] = {
    TargetSystem.JARBI: {
        "tono": "comercial, cercano",
        "formato_salida": "video corto (15-30s) con gancho en los primeros 3 segundos",
        "publico": "clientes potenciales del rubro del cliente",
    },
    TargetSystem.ALEXIO: {
        "tono": "consultivo, resolutivo",
        "formato_salida": "flujo de calificación y cierre por WhatsApp",
        "publico": "leads entrantes del negocio del cliente",
    },
    TargetSystem.VIBECLOUD: {
        "tono": "profesional, confiable",
        "formato_salida": "landing de una sola página con sección de precios",
        "publico": "visitantes fríos que llegan por redes o búsqueda",
    },
}

_FIELDS_WITH_DEFAULTS = ("tono", "formato_salida", "publico")


def apply_defaults(intent: Intent) -> Intent:
    preset = _PRESETS.get(intent.target_system, {})
    data = intent.model_dump()
    for field in _FIELDS_WITH_DEFAULTS:
        if not data.get(field) and field in preset:
            data[field] = preset[field]
            if field in data["datos_faltantes"]:
                data["datos_faltantes"].remove(field)
    return Intent(**data)
