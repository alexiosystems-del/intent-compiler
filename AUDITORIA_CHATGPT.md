# AUDITORÍA ARQUITECTÓNICA INDEPENDIENTE — Tercera opinión

## INTENT COMPILER vs. INTENT INTELLIGENCE ENGINE — JARVIS / ALEX IO / VIBECLOUD

**Rol:** Arquitecto principal de sistemas de IA, especialista en arquitecturas multiagente, LLM orchestration, Python/TypeScript, seguridad y SaaS multi-tenant.

**Para quién es esto:** el dueño de tres productos (uno solo, sin equipo de ingeniería grande) está decidiendo cuánta arquitectura construir antes de conectar nada a producción. Ya tiene dos opiniones encontradas (abajo). Necesita una tercera que no le haga ganar a la que ya tiene más texto — necesita la que sea correcta para su situación real: bajo ancho de banda, dos productos ya en producción con deuda técnica propia, y un tercero (Jarvis/Jarbi) que todavía no ejecuta acciones reales.

No aceptes ninguna de las dos propuestas por cortesía. Actuá como abogado del diablo contra ambas.

---

### 1. CONTEXTO

Tres productos:

- **JARVIS (Jarbi):** asistente personal multimodal (chat, voz, cámara), con memoria contextual y capacidad de ejecutar tareas vía herramientas y agentes. Hoy interpreta pedidos de contenido (ej. generar un video); todavía no ejecuta acciones con efectos reales sobre sistemas del cliente (no borra registros de un CRM, no envía correos de forma autónoma).
- **ALEX IO:** SaaS conversacional comercial multi-tenant (Node.js, Express, Supabase, WhatsApp y otros canales). Atiende, califica leads, vende y gestiona conversaciones. Ya está en producción, con deuda técnica propia (sin control formal de esquema/migraciones de base de datos, historial de escrituras que fallaban en silencio sin chequear errores).
- **VIBECLOUD:** SaaS de comercio y construcción de tiendas con IA (catálogo, inventario, sitios).

Un solo dueño opera los tres, sin equipo de ingeniería detrás — el ancho de banda real para mantener infraestructura nueva es bajo.

### 2. LAS DOS PROPUESTAS EN CONFLICTO

**Propuesta A — Intent Compiler (4 capas), ya construido y testeado:**
Un paquete Python standalone que resuelve un problema acotado: un pedido de *contenido* del cliente (un video, un copy de ventas, una landing) se convierte en una especificación completa antes de generarse — nunca ejecuta nada con efectos secundarios reales. Las 4 capas: Extractor de intención (JSON/Pydantic, modelo barato, salida forzada por tool-use) → Completado de defaults (Python puro, solo campos de forma: tono/formato/público, nunca datos de negocio) → Traductor de dialecto por producto (Jarbi/ALEX IO/VibeCloud) → Gatekeeper (bloquea solo si falta `objetivo` o `rubro`, devuelve una única pregunta). Regla de oro: ninguna capa inventa datos de negocio del cliente.

**Propuesta B — Intent Intelligence Engine (7 componentes), propuesta como evolución:**
Expande el núcleo a: Input multimodal → Intent Extractor → Context Engine (memoria episódica/semántica/de trabajo compartida) → Intent Normalizer (con procedencia de dato: explícito/inferido/default/desconocido) → Policy Engine & Gatekeeper (evalúa riesgo, permisos, reversibilidad, exige aprobación humana en acciones sensibles) → Task Compiler → Execution & Verification Engine (ejecuta, verifica, audita). JSON Schema ampliado con `tenant_id`, `memory_references`, bloque `execution` (`required_tools`, `required_permissions`, `risk_level`, `reversible`), bloque `validation` con `contradictions` y `confidence` calibrada. Un solo núcleo compartido por los tres productos, con dialectos/permisos propios por producto encima.

**La objeción ya planteada contra B (que vos tenés que estresar, no asumir):**
Las dos propuestas resuelven problemas distintos disfrazados de uno solo. A resuelve "interpretar un pedido de contenido" (sin efectos secundarios). Los ejemplos que justifican B — *"eliminá los clientes duplicados de mi CRM"*, *"enviá un correo"* — no son problemas de interpretar contenido: son problemas de **autorizar una acción de un agente con herramientas**, que hoy solo le compete a Jarbi, y ni siquiera a la versión actual de Jarbi. La hipótesis en disputa: conviene mantener A como está para el caso de contenido en los tres productos, y construir una capa de autorización/ejecución *separada*, específica de Jarbi, el día que Jarbi efectivamente empiece a tocar sistemas reales — en vez de fusionar ambos problemas en un núcleo de 7 capas que los tres productos cargan para siempre, aunque dos de ellos nunca ejecuten una acción irreversible.

### 3. TU TRABAJO

No valides ninguna de las dos arquitecturas por default. Buscá la mejor alternativa real, aunque no sea ninguna de las dos tal como están escritas.

Analizá específicamente:

**A. La hipótesis de separación (el punto central en disputa)**
- ¿Es correcto separar "compilador de intención de contenido" de "autorizador de acciones de agente", o hay una razón real para que sean el mismo componente desde el día uno?
- Si se separan: ¿qué comparten de verdad (filosofía, schema base, tooling) y qué NO deberían compartir nunca?
- Si se separan mal, ¿qué se rompe primero cuando Jarbi necesite ejecutar su primera acción real?

**B. Riesgo de sobre-ingeniería vs. riesgo de subdimensionar**
- Dado que es un solo operador sin equipo, sin bandwidth de sobra, y con deuda técnica ya existente en ALEX IO: ¿construir las 7 capas ahora es una inversión o un lastre?
- ¿Cuál de las dos arquitecturas tiene más probabilidad de terminar abandonada a medio construir?

**C. Context Engine compartido vs. contexto propio por producto**
- ALEX IO ya tiene memoria de conversación por lead, afinada para venta, en Supabase. ¿Reemplazarla por un Context Engine genérico compartido la mejora o la empobrece?
- ¿Es un cuello de botella / punto único de falla inevitable, o se puede evitar sin perder el valor de tener contexto compartido donde sí aporta (Jarbi)?

**D. El JSON Schema**
- ¿Conviene un schema base chico (objetivo, rubro, tono, formato, público, restricciones, datos_faltantes, nivel_confianza, y ahora procedencia por campo) extendido por dialecto, o un schema único con campos de ejecución/permisos que dos de los tres productos nunca van a llenar?
- Evaluá específicamente la crítica de que `execution.risk_level` / `required_permissions` / `reversible` son ruido para ALEX IO y VibeCloud hoy.

**E. Orden de implementación**
- Dado que Propuesta A ya está construida y testeada (6 tests en seco, sin integrar a ningún producto todavía): ¿tiene sentido conectarla ya a Jarbi-contenido/ALEX IO/VibeCloud mientras se diseña por separado la capa de autorización de Jarbi? ¿O hay que congelar todo hasta tener el diseño unificado?

### 4. EXIGENCIAS

No queremos un documento académico ni una validación cortés de ninguna de las dos posturas.

Para tu recomendación final, especificá:

- Veredicto sobre la hipótesis de separación (sección 3.A), con la razón, no solo la conclusión.
- Qué construir ahora, qué posponer, y qué de lo ya construido (Propuesta A) conviene reutilizar tal cual.
- Si recomendás un schema base + extensiones por dialecto, el schema base mínimo real (no la lista de campos de ninguna de las dos propuestas copiada sin filtrar).
- Riesgos concretos de tu propia recomendación, no solo de las ajenas.

### 5. REGLA FINAL

Si la respuesta correcta es "ninguna de las dos, hacé esto en cambio", decilo así de directo. No hay puntaje por estar de acuerdo con el dueño del documento ni con ninguna de las dos IAs anteriores.
