# ROBOK

Agente de IA para el **registro arquitectónico** de aplicaciones y tecnologías. Recibe solicitudes vía Slack, conduce el intake conversacional, valida contra criterios de arquitectura, presenta una propuesta estructurada al arquitecto aprobador (gate humano obligatorio), y ejecuta el registro en el sistema downstream.

## Inicio rápido

Ver [`specs/001-registro-arquitectonico/quickstart.md`](specs/001-registro-arquitectonico/quickstart.md)

## Comandos Slack disponibles

| Comando / Mención | Descripción |
|---|---|
| `@robok registrar` | Inicia el flujo de registro de una aplicación o tecnología |
| `/robok-historial` | Lista las últimas 10 solicitudes con su estado |
| `/robok-historial completada` | Filtra el historial por estado (`completada`, `rechazada`, `borrador`, etc.) |
| Botón *Ver detalle* | Muestra el historial de eventos de una solicitud (mensaje efímero) |

En el canal `#arch-approvals` el arquitecto recibe propuestas con botones:

| Botón | Acción |
|---|---|
| ✅ Aprobar | Abre modal de observaciones opcionales y continúa a ejecución |
| ✏️ Pedir modificaciones | Abre modal, notifica al solicitante y devuelve la solicitud a borrador |
| ❌ Rechazar | Abre modal de motivo obligatorio y cierra la solicitud |

## Tests

```bash
# Tests de dominio (sin credenciales, < 1 segundo)
uv run pytest tests/domain/

# Tests de integración end-to-end (SQLite en memoria, sin credenciales)
uv run pytest tests/integration/

# Suite completa
uv run pytest
```

## Arquitectura

```
robok/
├── domain/        # Lógica pura — nunca importa de infra/
│   ├── models.py
│   ├── ports.py
│   ├── roles/     # intake · validator · executor
│   └── workflow.py
└── infra/         # Adapters concretos
    ├── llm_adapter.py           # Anthropic SDK
    ├── storage_adapter.py       # SQLite + SQLAlchemy Core
    ├── notification_adapter.py  # Slack Bot API
    └── registration_adapter.py  # Stub → API real
```

Patrón: **Hexagonal Pragmático** — `domain/` nunca importa de `infra/`. Un adapter por port en el MVP.
