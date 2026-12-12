# Intent Compiler

Capa compartida para Jarbi, ALEX IO y VibeCloud: convierte lo que el
cliente dice (texto o nota de voz ya transcripta) en el prompt exacto que
necesita el modelo que ejecuta cada sistema -- sin inventar datos que el
cliente no dio.

## Por qué existe

Mandarle al modelo caro de ejecución lo que el cliente tipeó tal cual
funciona mal cuando el cliente es vago, ambiguo o da información a medias.
Este paquete separa esa conversión en 4 capas, cada una reemplazable sin
tocar las otras:

| Capa | Archivo | Qué hace | Usa modelo? |
|---|---|---|---|
| 1. Extractor de intención | `extractor.py` | Texto/voz del cliente -> `Intent` (objeto Pydantic estricto) | Sí -- Claude Haiku primero, con respaldo secuencial a DeepSeek y Gemini si Claude falla (mismo patrón que `services/llmProviderCaller.js` del repo Node de ALEX IO) |
| 2. Completado de defaults | `defaults.py` | Rellena huecos (tono, formato, público) con presets ya probados por sistema | No -- Python puro |
| 3. Traductor de dialecto | `dialects/*.py` | `Intent` completo -> `CompiledPrompt` (system + user prompt) específico de Jarbi / ALEX IO / VibeCloud | No -- plantillas Python |
| 4. Gatekeeper | `gatekeeper.py` | Chequea antes de ejecutar: si falta un dato crítico, devuelve UNA pregunta corta en vez de inventar | No -- Python puro |

```
input crudo del cliente
    -> Intent          (Capa 1, extractor.py)
    -> Intent completo (Capa 2, defaults.py)
    -> chequeo         (Capa 4, gatekeeper.py)
    -> CompiledPrompt  (Capa 3, dialects/*.py)
```

`IntentCompiler.compile()` en `compiler.py` orquesta las 4 capas. Es el
único punto de entrada que necesitan los tres sistemas.

## Instalación

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
# Opcionales -- respaldo si Claude falla o no está configurado. Se prueban
# en orden (Claude -> DeepSeek -> Gemini) hasta que uno responda; el que
# no tenga su key configurada se salta sin llamarlo.
export DEEPSEEK_API_KEY=sk-...
export GEMINI_API_KEY=...
```

## Uso

```python
from intent_compiler import IntentCompiler, TargetSystem

compiler = IntentCompiler()
compiled, gate = compiler.compile(
    "haceme un video vendiendo mi taller mecánico",
    TargetSystem.JARBI,
)

if not gate.ok:
    # gate.clarifying_question es la ÚNICA pregunta que hay que
    # devolverle al cliente -- no se dispara una lista de 10
    print(gate.clarifying_question)
else:
    # compiled.system_prompt / compiled.user_prompt van directo al
    # modelo de ejecución final (el que genera el video, redacta el
    # flujo de ventas, o arma la landing)
    print(compiled.system_prompt)
    print(compiled.user_prompt)
```

Demo real de punta a punta (hace una llamada real a Claude Haiku, tiene
costo):

```bash
python examples/demo.py
```

## Tests

Los tests no llaman a la API -- stubean la Capa 1 y validan defaults,
gatekeeper y dialectos de forma gratis:

```bash
pytest
```

## Servicio HTTP (para Wolf/Jarbi y ALEX IO, que son Node)

VibeCloud es Python y sigue importando el paquete directo, sin esto. Wolf y
ALEX IO son Node/TypeScript en Render, así que llaman a este paquete por
HTTP en vez de necesitar un runtime de Python en su propio proceso.

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
export INTENT_COMPILER_SERVICE_KEY=algo-secreto   # opcional en local, obligatorio en Render
uvicorn service.main:app --reload
```

`POST /v1/compile` con body `{"raw_input": "...", "target_system": "jarbi"|"alexio"|"vibecloud"}`
y header `Authorization: Bearer <INTENT_COMPILER_SERVICE_KEY>` (si está seteada).
Devuelve `{"ok": true, "system_prompt", "user_prompt", "metadata"}` o,
si el gatekeeper bloqueó, `{"ok": false, "clarifying_question", "reason"}`.

Deploy en Render: servicio Docker nuevo apuntando a este repo (usa el
`Dockerfile` de la raíz), con `ANTHROPIC_API_KEY` e
`INTENT_COMPILER_SERVICE_KEY` cargadas ahí -- eso lo hace el dueño, no
queda en este repo.

## Agregar un cuarto sistema

1. Crear `dialects/nuevo_sistema.py` con una función `compile(intent) -> CompiledPrompt`.
2. Agregar el valor a `TargetSystem` en `schema.py`.
3. Registrarlo en `dialects/__init__.py`.
4. (Opcional) Agregar sus presets a `_PRESETS` en `defaults.py`.

El orquestador (`compiler.py`) y el gatekeeper no cambian.

## Regla de oro

Ninguna capa inventa datos de negocio del cliente (precios, nombre,
catálogo, testimonios). Lo que no se puede inferir queda en
`datos_faltantes` o dispara la pregunta del gatekeeper -- nunca se
completa con un valor inventado. Los únicos campos con default automático
son de forma (tono, formato, público), nunca de contenido del negocio.
