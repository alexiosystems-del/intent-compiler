"""Layer 3 -- interfaz de traductor de dialecto.

Cada sistema destino (Jarbi, ALEX IO, VibeCloud, o el que venga después)
tiene un módulo acá que sabe convertir un Intent ya completo en el prompt
exacto que espera su propio modelo de ejecución.
"""
from __future__ import annotations
from typing import Protocol
from ..schema import Intent, CompiledPrompt


class Dialect(Protocol):
    def compile(self, intent: Intent) -> CompiledPrompt: ...
