# Research: Registro Arquitectónico — Decisiones Técnicas

**Branch**: `001-registro-arquitectonico` | **Date**: 2026-05-06
**Basado en**: `docs/superpowers/specs/2026-05-06-clean-architecture-design.md`

---

## Decisión 1 — LLM

**Decision**: Anthropic SDK con Claude (modelo a definir en código — `claude-sonnet-4-5` o superior)

**Rationale**: Ya está en la arquitectura. El `LLMPort.completar()` usa Anthropic SDK directamente en `infra/llm_adapter.py`. Sin capa de abstracción de proveedor — acoplamiento honesto.

**Alternatives considered**: OpenAI, Bedrock — descartados. No hay razón real para un segundo proveedor en el MVP.

---

## Decisión 2 — Storage

**Decision**: SQLite con SQLAlchemy (ORM) para el MVP

**Rationale**: Cero servidores. El MVP corre en un entorno controlado con volumen bajo (decenas de solicitudes por mes, no miles). SQLite es suficiente y elimina la complejidad de provisionar y conectar PostgreSQL. Cuando el volumen o los requerimientos de concurrencia lo justifiquen, cambiar el adapter de storage es un cambio en un solo archivo (`infra/storage_adapter.py`).

**Alternatives considered**:
- PostgreSQL: más potente pero requiere servidor, credenciales, migraciones más pesadas — overhead innecesario para el MVP
- JSON files en disco: demasiado frágil para trazabilidad auditada

**Constraint**: La base de datos del MVP no es compartida entre instancias. Asunción válida dado el scope del MVP.

---

## Decisión 3 — Canal de notificación y aprobación (arquitecto)

**Decision**: Slack con Bot API + Interactive Components (botones de aprobación)

**Rationale**: La org usa Slack. El arquitecto aprobador recibe un mensaje estructurado en un canal dedicado con tres botones: ✅ Aprobar / ✏️ Pedir modificaciones / ❌ Rechazar. Sin necesidad de una UI propia. El `NotificationPort.enviar_propuesta_a_arquitecto()` envía el mensaje; el bot recibe el callback del botón y reanuda el workflow.

**Alternatives considered**:
- Email: posible pero sin botones de acción — requeriría un link a una UI propia
- GitHub Issues: overhead de auth y UI, más complejo que Slack para este caso
- CLI con input manual: demasiado acoplado al entorno local del arquitecto

**Note**: Si la org no tiene Slack, el swap se limita a `infra/notification_adapter.py`.

---

## Decisión 4 — Canal de entrada (solicitante)

**Decision**: Slack Bot — mismo bot que el canal de aprobación

**Rationale**: Reutilizar la misma infraestructura de Slack. El solicitante menciona al bot en un canal definido o lo contacta por DM. El bot conduce el flujo conversacional del Intake. Un solo bot, dos tipos de interacción (conversacional para el solicitante, interactiva para el arquitecto).

**Alternatives considered**:
- CLI: más simple de implementar, pero requiere que el solicitante tenga acceso al entorno donde corre ROBOK — impráctica para el caso real
- Web form: requiere UI propia — fuera del scope del MVP
- Email: sin estado de conversación, difícil de conducir el flujo iterativo del Intake

---

## Decisión 5 — Criterios arquitectónicos (fuente de datos)

**Decision**: Archivos YAML en el repo bajo `criteria/`

**Rationale**: Los criterios (stacks aprobados, convenciones de naming, etc.) son conocimiento de negocio versionado. Vivir en el repo los hace auditables, fáciles de actualizar por el equipo de arquitectura sin tocar código, y no requieren UI de administración. El `StoragePort.obtener_criterios()` lee el YAML y devuelve `CriteriosArquitectura` — el dominio nunca sabe si viene de YAML, BD o API.

**Structure**:
```
criteria/
├── stacks_aprobados.yaml       # lista de stacks válidos
├── convenciones_naming.yaml    # reglas de naming por tipo de entidad
└── dominios_negocio.yaml       # áreas de negocio reconocidas
```

**Alternatives considered**:
- Tabla en BD: requiere UI para administrar, más overhead
- Hardcoded en código: no editable sin deploy

---

## Decisión 6 — Sistema de registro downstream

**Decision**: Stub adapter por defecto; integración real a definir con el equipo de arquitectura

**Rationale**: El sistema de registro downstream (donde viven los IDs de apps y tecnologías) tiene una API propietaria que no está documentada en este spec. El `RegistrationSystemPort.ejecutar_registro()` tendrá una implementación stub (`infra/registration_adapter.py`) que loguea la acción y devuelve un ID simulado hasta que la integración real esté disponible. El MVP puede validar el flujo completo con el stub; la integración real es un task independiente.

**Integration task**: Levantar con el equipo de arquitectura cuál es la interfaz del sistema actual (REST API, CLI, BD directa) y construir el adapter correspondiente.

---

## Decisión 7 — Framework de Slack Bot

**Decision**: `slack-bolt` (Python SDK oficial de Slack)

**Rationale**: SDK oficial, mantiene sesión de conversación, maneja los callbacks de Interactive Components nativamente, soporte de eventos asíncronos. Compatible con FastAPI o modo socket para desarrollo local.

**Deployment mode para MVP**: Socket Mode (sin need de URL pública durante desarrollo; se puede migrar a HTTP + webhook cuando haya deploy real).

---

## Stack final del MVP

| Componente | Tecnología |
|---|---|
| Lenguaje | Python 3.12 |
| LLM | Anthropic SDK (`anthropic`) |
| Storage | SQLite + SQLAlchemy |
| Bot / Canal | Slack (`slack-bolt`) |
| Testing | pytest |
| Gestión de deps | uv + pyproject.toml |
| Criterios | YAML (`pyyaml`) |
| Config / Secrets | Variables de entorno (`.env` local) |

Sin frameworks web, sin Docker obligatorio para el MVP local, sin message broker, sin caché.
