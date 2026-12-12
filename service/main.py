"""Microservicio HTTP sobre intent_compiler -- para que Wolf (Jarbi) y ALEX IO
(ambos Node/TypeScript) puedan llamar al compilador sin necesitar un runtime
de Python en su propio proceso. VibeCloud es Python y sigue importando
`intent_compiler` directo, sin pasar por este servicio.

Decisión del dueño (10 dic 2026): microservicio HTTP, no subprocess (Render
no garantiza Python en el buildpack de un servicio Node) ni reescritura en
TypeScript (duplicaría las 4 capas en dos lenguajes).
"""
from __future__ import annotations

import os
import logging

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ValidationError

from intent_compiler.compiler import IntentCompiler
from intent_compiler.schema import TargetSystem

logger = logging.getLogger("intent_compiler.service")

SERVICE_KEY = os.environ.get("INTENT_COMPILER_SERVICE_KEY", "").strip()
if not SERVICE_KEY:
    logger.warning(
        "INTENT_COMPILER_SERVICE_KEY no está seteada -- el servicio queda sin "
        "autenticación. Está bien en local; en Render, seteala antes de exponer "
        "el servicio a internet."
    )

app = FastAPI(title="intent-compiler-service", version="1.0.0")
_compiler = IntentCompiler()


class CompileRequest(BaseModel):
    raw_input: str
    target_system: TargetSystem


class CompileResponse(BaseModel):
    ok: bool
    system_prompt: str | None = None
    user_prompt: str | None = None
    metadata: dict = {}
    clarifying_question: str | None = None
    reason: str | None = None
    # 12 dic 2026: campos crudos de la Capa 1+2 (ya con defaults aplicados),
    # siempre presentes (incluso si el gatekeeper bloqueó) -- para que un
    # sistema destino con su propio pipeline de prompts (ver ALEX IO -- Prompt
    # Wizard) pueda pre-llenar SUS campos en vez de usar el CompiledPrompt
    # genérico del dialecto. Campo nuevo, no rompe a ningún caller existente.
    intent: dict | None = None


def _check_auth(authorization: str | None) -> None:
    if not SERVICE_KEY:
        return
    expected = f"Bearer {SERVICE_KEY}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="unauthorized")


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/v1/compile", response_model=CompileResponse)
def compile_intent(
    body: CompileRequest,
    authorization: str | None = Header(default=None),
) -> CompileResponse:
    _check_auth(authorization)

    try:
        intent, compiled, gate = _compiler.compile_with_intent(body.raw_input, body.target_system)
    except Exception as exc:  # noqa: BLE001 -- error real del lado de Anthropic/API, no un bug nuestro
        logger.exception("Fallo compilando intención para target_system=%s", body.target_system)
        raise HTTPException(status_code=502, detail=f"compile_failed: {exc}") from exc

    intent_dict = intent.model_dump(mode="json")

    if not gate.ok:
        return CompileResponse(
            ok=False,
            clarifying_question=gate.clarifying_question,
            reason=gate.reason,
            intent=intent_dict,
        )

    return CompileResponse(
        ok=True,
        system_prompt=compiled.system_prompt,
        user_prompt=compiled.user_prompt,
        metadata=compiled.metadata,
        intent=intent_dict,
    )
