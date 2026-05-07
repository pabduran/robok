# C4 — Diagrama de Contenedores

Muestra qué contenedores componen el sistema ROBOK y cómo se conectan con sistemas externos.

```mermaid
C4Container
    title ROBOK — Contenedores

    Person(solicitante, "Solicitante", "Equipo de desarrollo. Solicita registro de app o tecnología vía Slack DM.")
    Person(arquitecto, "Arquitecto", "Gerencia de arquitectura. Revisa la propuesta y decide aprobar, modificar o rechazar.")

    System_Boundary(robok, "ROBOK") {
        Container(app, "ROBOK Application", "Python 3.12 · slack-bolt", "Orquesta el flujo de 4 roles: intake conversacional, validación arquitectónica, gate de aprobación humana y ejecución del registro.")
        ContainerDb(db, "SQLite Database", "SQLite · SQLAlchemy Core", "Persiste solicitudes, propuestas, decisiones y trazas de auditoría inmutables.")
    }

    System_Ext(slack, "Slack", "Plataforma de comunicación. Canal de intake conversacional (DM) y canal de aprobaciones (Block Kit).")
    System_Ext(anthropic, "Anthropic Claude API", "LLM externo. Apoya validaciones con lenguaje natural cuando el ValidatorRole lo requiere.")
    System_Ext(reg_system, "Registration System", "Sistema downstream de la organización. Asigna IDs oficiales a apps y tecnologías registradas. Actualmente stub.")

    Rel(solicitante, slack, "Conversa con @robok via DM", "Slack Socket Mode")
    Rel(arquitecto, slack, "Revisa propuesta y pulsa botón de decisión", "Slack Block Kit")
    Rel(slack, app, "Eventos de mensajes y acciones de botones", "slack-bolt")
    Rel(app, slack, "Envía preguntas, propuestas y notificaciones", "Slack Web API / HTTPS")
    Rel(app, db, "Lee y escribe solicitudes, propuestas, decisiones, trazas", "SQLAlchemy Core")
    Rel(app, anthropic, "Solicita completaciones de lenguaje natural", "anthropic SDK / HTTPS")
    Rel(app, reg_system, "Ejecuta el registro oficial (stub: genera ID local)", "HTTP / API")
```

## Notas

| Contenedor | Instancias | Persistence |
|---|---|---|
| ROBOK Application | 1 proceso Python | Stateless entre requests; estado en SQLite |
| SQLite Database | 1 archivo `robok.db` | Durable en disco |

**Solo backend.** No hay frontend web — la UI es Slack. No hay cache ni colas en el MVP.

**Un adapter por port:** el diseño hexagonal usa un único adapter concreto por interface; sin intercambiabilidad prematura.
