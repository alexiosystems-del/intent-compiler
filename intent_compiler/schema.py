"""Intent Compiler -- shared structured-intent schema used across Jarbi, ALEX IO and VibeCloud."""
from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class TargetSystem(str, Enum):
    JARBI = "jarbi"
    ALEXIO = "alexio"
    VIBECLOUD = "vibecloud"


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Intent(BaseModel):
    """What the client actually wants, extracted from raw text or a voice transcript.

    Every field the client didn't say explicitly stays None here -- Layer 2
    (defaults.py) fills gaps, this layer never guesses.
    """

    raw_input: str
    target_system: TargetSystem

    objetivo: Optional[str] = Field(None, description="Qué quiere lograr el cliente, en sus propias palabras")
    rubro: Optional[str] = Field(None, description="Rubro o industria del negocio del cliente")
    tono: Optional[str] = Field(None, description="Tono: formal, casual, aspiracional, etc.")
    formato_salida: Optional[str] = Field(None, description="Forma del entregable: video, landing, flujo de WhatsApp, etc.")
    publico: Optional[str] = Field(None, description="Público objetivo del entregable")
    restricciones: list[str] = Field(default_factory=list, description="Restricciones explícitas que dio el cliente (presupuesto, duración, cosas a evitar)")

    datos_faltantes: list[str] = Field(default_factory=list, description="Campos que no se pudieron inferir y que importan para la calidad del resultado")
    nivel_confianza: ConfidenceLevel = ConfidenceLevel.MEDIUM


class CompiledPrompt(BaseModel):
    target_system: TargetSystem
    system_prompt: str
    user_prompt: str
    metadata: dict = Field(default_factory=dict)


class GateResult(BaseModel):
    ok: bool
    clarifying_question: Optional[str] = None
    reason: Optional[str] = None
