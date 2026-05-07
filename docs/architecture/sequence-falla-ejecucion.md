# Secuencia — Falla en Ejecución

El arquitecto aprobó pero el sistema downstream falla al intentar registrar. La solicitud queda como `rechazada` y el error queda trazado.

```mermaid
sequenceDiagram
    participant Workflow
    participant Storage as SQLiteStorageAdapter
    participant ExecutorRole
    participant RegSystem as StubRegistrationAdapter
    participant SlackAdapter as SlackNotificationAdapter
    actor Solicitante

    Note over Workflow: Aprobación del arquitecto completada.<br/>solicitud.estado = ejecutando

    Workflow->>ExecutorRole: ejecutar(propuesta, decision, storage, registration, notifications)
    ExecutorRole->>RegSystem: ejecutar_registro(propuesta)
    RegSystem-->>ExecutorRole: RegistrationError (falla en sistema downstream)

    ExecutorRole->>Storage: guardar solicitud [ejecutando → rechazada]
    ExecutorRole->>Storage: registrar EventoTraza(rol=ejecutor, accion=error, payload={error_detail, propuesta_id})
    ExecutorRole->>SlackAdapter: notificar_solicitante(solicitud, mensaje_error)
    SlackAdapter->>Solicitante: DM — "Hubo un error al registrar tu solicitud. El equipo fue notificado."

    ExecutorRole-->>Workflow: propaga RegistrationError
```

## Estado final

`solicitud.estado = rechazada`

La traza completa (incluyendo el error) queda en `eventos_traza` y es consultable. La solicitud puede reabrirse manualmente una vez que el sistema downstream esté disponible.

## Diferencia con rechazo por arquitecto

| | Rechazo por arquitecto | Falla de ejecución |
|---|---|---|
| **Quién decide** | Arquitecto (humano) | Sistema downstream (técnico) |
| **Acción del arquitecto** | `Decision.accion = "rechazar"` | `Decision.accion = "aprobar"` |
| **Origen del error** | Decisión de negocio | Error de infraestructura |
| **Estado final** | `rechazada` | `rechazada` |
| **Recuperación** | Nueva solicitud con correcciones | Retry manual tras fix del downstream |
