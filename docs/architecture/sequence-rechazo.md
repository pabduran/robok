# Secuencia — Rechazo por el Arquitecto

El arquitecto rechaza la propuesta. La solicitud queda cerrada como `rechazada` y el solicitante es notificado con el motivo.

```mermaid
sequenceDiagram
    actor Arquitecto
    participant Slack
    participant SlackAdapter as SlackNotificationAdapter
    participant Workflow
    participant Storage as SQLiteStorageAdapter
    actor Solicitante

    Note over Workflow: Intake y validación completados.<br/>solicitud.estado = pendiente_aprobacion

    Workflow->>SlackAdapter: enviar_propuesta_a_arquitecto(propuesta)
    SlackAdapter->>Slack: Block Kit al canal #arch-approvals
    Slack->>Arquitecto: propuesta con validaciones y 3 botones

    Workflow->>SlackAdapter: solicitar_decision(propuesta) [bloquea hasta respuesta]

    Arquitecto->>Slack: ❌ Rechazar
    Slack->>SlackAdapter: action event "rechazar" → abre modal
    SlackAdapter->>Slack: modal con campo "Motivo de rechazo"
    Arquitecto->>Slack: ingresa motivo y confirma
    Slack->>SlackAdapter: modal submit con motivo
    SlackAdapter->>SlackAdapter: crear Decision(accion="rechazar", observaciones=motivo, arquitecto_id)
    SlackAdapter-->>Workflow: decision

    Workflow->>Storage: guardar solicitud [pendiente_aprobacion → rechazada]
    Workflow->>Storage: registrar EventoTraza(rol=aprobador, accion=rechazar, payload={motivo})
    Workflow->>SlackAdapter: notificar_solicitante(solicitud, "Solicitud rechazada")
    SlackAdapter->>Slack: DM al solicitante
    Slack->>Solicitante: "Tu solicitud fue rechazada. Motivo: [motivo]"

    Workflow-->>SlackAdapter: raise SolicitudRechazada
```

## Estado final

`solicitud.estado = rechazada`

La solicitud es terminal — no puede reactivarse. El solicitante debe abrir una nueva solicitud si desea reintentar.
