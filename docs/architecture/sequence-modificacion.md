# Secuencia — Modificación Solicitada por el Arquitecto

El arquitecto pide cambios antes de aprobar. La solicitud vuelve a `borrador` con el feedback registrado; el solicitante debe reiniciar el flujo con las correcciones.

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

    Arquitecto->>Slack: ✏️ Pedir modificaciones
    Slack->>SlackAdapter: action event "modificar" → abre modal
    SlackAdapter->>Slack: modal con campos editables y campo de feedback
    Arquitecto->>Slack: ingresa cambios requeridos y confirma
    Slack->>SlackAdapter: modal submit con feedback
    SlackAdapter->>SlackAdapter: crear Decision(accion="modificar", observaciones=feedback, arquitecto_id)
    SlackAdapter-->>Workflow: decision

    Workflow->>Storage: guardar solicitud [pendiente_aprobacion → borrador]
    Workflow->>Storage: registrar EventoTraza(rol=aprobador, accion=modificar, payload={feedback})
    Workflow->>SlackAdapter: notificar_solicitante(solicitud, feedback)
    SlackAdapter->>Slack: DM al solicitante
    Slack->>Solicitante: "Tu solicitud requiere modificaciones: [feedback]"

    Workflow-->>SlackAdapter: raise SolicitudRequiereModificaciones

    Note over Solicitante: El solicitante corrige la información<br/>y vuelve a iniciar con @robok registrar.<br/>El historial anterior queda en la traza.
```

## Estado final

`solicitud.estado = borrador`

La solicitud no es terminal — el historial queda preservado en `eventos_traza`. Al reabrir, el solicitante puede consultar el feedback con `/robok-historial` o el botón "Ver detalle".
