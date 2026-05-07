# Quickstart: Registro Arquitectónico MVP

**Prerequisitos**: Python 3.12+, `uv`, cuenta Slack con permisos de crear bots

---

## 1. Clonar y configurar entorno

```bash
git clone <repo>
cd robok
uv sync
```

## 2. Configurar credenciales

Copiar `.env.example` a `.env` y completar:

```env
# Anthropic
ANTHROPIC_API_KEY=sk-ant-...

# Slack Bot
SLACK_BOT_TOKEN=xoxb-...
SLACK_APP_TOKEN=xapp-...       # Para Socket Mode
SLACK_APPROVAL_CHANNEL=C0123ABC  # ID del canal #arch-approvals

# Storage
DATABASE_URL=sqlite:///./robok.db

# Registration system (stub por defecto)
REGISTRATION_SYSTEM_URL=stub     # Cambiar por URL real cuando esté disponible
```

## 3. Cargar criterios arquitectónicos

Editar los archivos en `robok/criteria/` con los valores reales de la organización:

- `robok/criteria/stacks_aprobados.yaml` — tecnologías aceptadas (por categoría)
- `robok/criteria/convenciones_naming.yaml` — prefijos, longitud máxima, separador
- `robok/criteria/dominios_negocio.yaml` — áreas de negocio reconocidas

> La base de datos SQLite se inicializa automáticamente al arrancar el bot.

## 4. Correr el bot

```bash
uv run python main.py
```

El bot arranca en Socket Mode (sin URL pública). Verificar en la consola:

```
⚡ ROBOK bot corriendo en Socket Mode
```

## 5. Probar el flujo

En Slack, enviar al bot:

```
@robok quiero registrar una nueva aplicación
```

El bot conduce el flujo de Intake. Al completarse, revisar el canal `#arch-approvals` para ver la propuesta.

---

## Estructura del proyecto

```
robok/
├── domain/
│   ├── models.py          # Entidades: Solicitud, Propuesta, Decisión, EventoTraza
│   ├── ports.py           # Interfaces abstractas (LLMPort, StoragePort, ...)
│   ├── roles/
│   │   ├── intake.py      # Normaliza y completa la solicitud
│   │   ├── validator.py   # Aplica criterios arquitectónicos
│   │   └── executor.py    # Ejecuta el registro downstream
│   └── workflow.py        # Orquesta los 4 roles y los estados
├── infra/
│   ├── llm_adapter.py           # Anthropic SDK
│   ├── storage_adapter.py       # SQLite + SQLAlchemy Core
│   ├── notification_adapter.py  # Slack Bot API
│   └── registration_adapter.py  # Stub (→ API real cuando esté disponible)
├── criteria/
│   ├── stacks_aprobados.yaml
│   ├── convenciones_naming.yaml
│   └── dominios_negocio.yaml
├── tests/
│   ├── domain/            # Tests rápidos con mocks de ports
│   └── integration/       # Tests contra infraestructura real
├── main.py                # Entry point: wires adapters → workflow → Slack bot
├── pyproject.toml
└── .env.example
```

---

## Notas para el desarrollo

- **Tests de dominio**: `uv run pytest tests/domain/` — no necesitan credenciales, corren en milisegundos
- **Tests de integración**: `uv run pytest tests/integration/` — usan SQLite en memoria, no necesitan credenciales
- **Regla de oro**: `domain/` nunca importa de `infra/`. Si ves un import así, es un bug de arquitectura.
- **Adapter de registro**: `REGISTRATION_SYSTEM_URL=stub` hace que el executor loguee la acción sin llamar a ningún sistema. El ID generado en modo stub es `STUB-{uuid}`.
