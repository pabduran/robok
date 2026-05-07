# Secuencia — Flujo Feliz

Solicitud completa que pasa intake, validación, aprobación del arquitecto y ejecución exitosa.

```mermaid
sequenceDiagram
    actor Solicitante
    participant Slack
    participant SlackAdapter as SlackNotificationAdapter
    participant Workflow
    participant IntakeRole
    participant ValidatorRole
    participant Storage as SQLiteStorageAdapter
    participant RegSystem as StubRegistrationAdapter
    participant ExecutorRole
    actor Arquitecto

    %% ── INTAKE CONVERSACIONAL ──────────────────────────────────────
    Solicitante->>Slack: @robok registrar
    Slack->>SlackAdapter: evento mensaje
    SlackAdapter->>SlackAdapter: iniciar_conversacion(user_id)

    loop 6 preguntas secuenciales
        SlackAdapter->>Slack: pregunta (tipo / nombre / propósito / stack / dueño / área)
        Slack->>Solicitante: pregunta
        Solicitante->>Slack: respuesta
        Slack->>SlackAdapter: evento mensaje
        SlackAdapter->>SlackAdapter: validar campo y avanzar índice
    end

    SlackAdapter->>Workflow: procesar_solicitud(solicitud)

    %% ── INTAKE ROLE ────────────────────────────────────────────────
    Workflow->>IntakeRole: procesar(solicitud, storage)
    IntakeRole->>IntakeRole: normalizar campos (strip, lowercase)
    IntakeRole->>IntakeRole: validar completitud — todos los campos requeridos presentes
    IntakeRole->>Storage: guardar_solicitud(solicitud) [borrador → en_validacion]
    Storage-->>IntakeRole: ok
    IntakeRole->>Storage: registrar EventoTraza(rol=intake, accion=normalizar)
    IntakeRole-->>Workflow: solicitud normalizada

    %% ── VALIDATOR ROLE ─────────────────────────────────────────────
    Workflow->>ValidatorRole: procesar(solicitud, storage)
    ValidatorRole->>Storage: obtener_criterios()
    Storage-->>ValidatorRole: CriteriosArquitectura
    ValidatorRole->>Storage: buscar_registros_similares(nombre)
    Storage-->>ValidatorRole: registros existentes
    ValidatorRole->>ValidatorRole: check duplicados (SequenceMatcher ≥ 0.6)
    ValidatorRole->>ValidatorRole: check stack aprobado
    ValidatorRole->>ValidatorRole: check naming conventions (prefijo, longitud, sin espacios)
    ValidatorRole->>ValidatorRole: check dueño técnico no vacío
    ValidatorRole->>Storage: guardar Propuesta + EventoTraza(rol=validador)
    Storage-->>ValidatorRole: ok
    ValidatorRole-->>Workflow: propuesta (sin alertas)

    %% ── GATE HUMANO — APROBACIÓN ───────────────────────────────────
    Workflow->>SlackAdapter: enviar_propuesta_a_arquitecto(propuesta)
    SlackAdapter->>Slack: Block Kit al canal #arch-approvals
    Slack->>Arquitecto: propuesta con validaciones y 3 botones

    Workflow->>SlackAdapter: solicitar_decision(propuesta) [bloquea hasta respuesta]

    Arquitecto->>Slack: ✅ Aprobar
    Slack->>SlackAdapter: action event "aprobar"
    SlackAdapter->>SlackAdapter: crear Decision(accion="aprobar", arquitecto_id)
    SlackAdapter-->>Workflow: decision

    %% ── EJECUCIÓN ──────────────────────────────────────────────────
    Workflow->>Storage: guardar solicitud [pendiente_aprobacion → ejecutando]
    Workflow->>ExecutorRole: ejecutar(propuesta, decision, storage, registration, notifications)
    ExecutorRole->>RegSystem: ejecutar_registro(propuesta)
    RegSystem-->>ExecutorRole: id_asignado ("STUB-AB12CD34")
    ExecutorRole->>Storage: guardar solicitud [ejecutando → completada]
    ExecutorRole->>Storage: registrar EventoTraza(rol=ejecutor, accion=completar, payload={id})
    ExecutorRole->>SlackAdapter: notificar_solicitante(solicitud, id_asignado)
    SlackAdapter->>Slack: DM al solicitante
    Slack->>Solicitante: "Registro completado. ID: STUB-AB12CD34"
    ExecutorRole-->>Workflow: id_asignado
```

## Estado final

`solicitud.estado = completada`

Eventos registrados: `intake.normalizar` → `validador.generar_propuesta` → `aprobador.aprobar` → `ejecutor.completar`
