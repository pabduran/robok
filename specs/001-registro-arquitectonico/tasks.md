# Tasks: Registro Arquitectónico de Apps y Tecnologías

**Input**: Design documents from `specs/001-registro-arquitectonico/`
**Branch**: `001-registro-arquitectonico`
**Stack**: Python 3.12, Anthropic SDK, slack-bolt, SQLAlchemy Core, SQLite, PyYAML

**Organization**: Tareas agrupadas por user story. Cada story es un incremento independiente y testeable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Puede correr en paralelo (archivos distintos, sin dependencias incompletas)
- **[Story]**: User story al que pertenece (US1–US4)
- Paths relativos a la raíz del repo

---

## Phase 1: Setup (Infraestructura inicial)

**Purpose**: Estructura del proyecto y configuración base

- [x] T001 Crear estructura de directorios: `robok/domain/roles/`, `robok/infra/`, `robok/criteria/`, `tests/domain/`, `tests/integration/`
- [x] T002 Crear `pyproject.toml` con dependencias: `anthropic`, `slack-bolt`, `sqlalchemy`, `pyyaml`, `python-dotenv`, `pytest`
- [x] T003 [P] Crear `.env.example` con variables requeridas: `ANTHROPIC_API_KEY`, `SLACK_BOT_TOKEN`, `SLACK_APP_TOKEN`, `SLACK_APPROVAL_CHANNEL`, `DATABASE_URL`, `REGISTRATION_SYSTEM_URL`
- [x] T004 [P] Crear archivos YAML de criterios con datos de muestra en `robok/criteria/stacks_aprobados.yaml`, `robok/criteria/convenciones_naming.yaml`, `robok/criteria/dominios_negocio.yaml`
- [x] T005 [P] Crear `tests/domain/conftest.py` con mocks de los 4 ports: `LLMPortMock`, `StoragePortMock`, `NotificationPortMock`, `RegistrationPortMock`

---

## Phase 2: Foundational (Prerequisitos que bloquean todas las stories)

**Purpose**: Domain core + adapters de infraestructura. Ninguna story puede comenzar sin esto.

**⚠️ CRÍTICO**: No iniciar trabajo de stories hasta que esta fase esté completa.

- [x] T006 Implementar todas las entidades del dominio en `robok/domain/models.py`: `EstadoSolicitud`, `Solicitud`, `ResultadoValidacion`, `Propuesta`, `Decisión`, `EventoTraza`, `CriteriosArquitectura` — con transiciones de estado válidas
- [x] T007 Definir los 4 ports en `robok/domain/ports.py`: `LLMPort`, `StoragePort`, `NotificationPort`, `RegistrationSystemPort` con todos los métodos abstractos del architecture doc
- [x] T008 [P] Implementar `StorageAdapter` en `robok/infra/storage_adapter.py`: inicialización de esquema SQLite, `guardar_solicitud`, `obtener_solicitud`, `registrar_evento`, `obtener_criterios` (lee YAML), `buscar_registros_similares`
- [x] T009 [P] Implementar `StubRegistrationAdapter` en `robok/infra/registration_adapter.py`: `ejecutar_registro` loguea la acción y retorna `STUB-{uuid}` cuando `REGISTRATION_SYSTEM_URL=stub`
- [x] T010 Implementar `AnthropicLLMAdapter` en `robok/infra/llm_adapter.py`: `completar(prompt, contexto)` llama a Anthropic SDK con manejo de errores y logging
- [x] T011 Implementar `SlackNotificationAdapter` skeleton en `robok/infra/notification_adapter.py`: clase con referencias a `slack_bolt.App`, métodos `enviar_propuesta_a_arquitecto` y `notificar_solicitante` (implementación completa en US1/US2)
- [x] T012 Crear `main.py`: wiring de adapters → `Workflow`, arranque del bot Slack en Socket Mode con configuración desde `.env`

**Checkpoint**: Correr `uv run pytest tests/domain/` — deben pasar los mocks base de conftest.py

---

## Phase 3: User Story 1 — Flujo de registro exitoso (Priority: P1) 🎯 MVP

**Goal**: Un solicitante puede iniciar una solicitud en Slack, el agente conduce el intake, valida la solicitud y la envía al arquitecto para aprobación. Una vez aprobada, el ID queda registrado.

**Independent Test**: Enviar una solicitud real al bot de Slack y verificar que el flujo llega hasta el canal `#arch-approvals` con la propuesta estructurada, y que al aprobarla el ID queda en el storage.

### Intake (robok/domain/roles/intake.py)

- [ ] T013 [US1] Implementar `IntakeRole.normalizar(solicitud, llm, storage)` en `robok/domain/roles/intake.py`: usa `LLMPort.completar()` con prompt que identifica campos faltantes y normaliza los presentes; persiste cambios de estado; registra `EventoTraza`
- [ ] T014 [P] [US1] Escribir tests de dominio para `IntakeRole` en `tests/domain/test_intake.py`: test de normalización completa, test con campos faltantes, test de trazabilidad

### Validador (robok/domain/roles/validator.py)

- [ ] T015 [US1] Implementar `ValidatorRole.validar(solicitud, llm, storage)` en `robok/domain/roles/validator.py`: ejecuta las 4 validaciones (duplicados via `buscar_registros_similares`, stack via `CriteriosArquitectura`, naming, dueño técnico); genera `Propuesta` con `ResultadoValidacion` por validación y lista de alertas; registra `EventoTraza`
- [ ] T016 [P] [US1] Escribir tests de dominio para `ValidatorRole` en `tests/domain/test_validator.py`: test sin alertas (todo válido), test con stack inválido, test con duplicado detectado, test con dueño técnico faltante

### Ejecutor (robok/domain/roles/executor.py)

- [ ] T017 [US1] Implementar `ExecutorRole.ejecutar(propuesta, storage, registration, notifications)` en `robok/domain/roles/executor.py`: llama a `RegistrationSystemPort.ejecutar_registro()`, notifica al solicitante, actualiza estado a `completada` o `rechazada` si falla; registra `EventoTraza`
- [ ] T018 [P] [US1] Escribir tests de dominio para `ExecutorRole` en `tests/domain/test_executor.py`: test de ejecución exitosa, test de fallo del sistema downstream

### Workflow + Slack Intake

- [ ] T019 [US1] Implementar `Workflow` en `robok/domain/workflow.py`: recibe los 4 ports por parámetro (DI), orquesta `IntakeRole → ValidatorRole → (espera Decisión) → ExecutorRole`, valida transiciones de estado, delega a `NotificationPort` para el gate del arquitecto
- [ ] T020 [US1] Implementar flujo conversacional de Intake en `robok/infra/notification_adapter.py`: escuchar mención del bot en Slack, iniciar `Solicitud`, conducir preguntas campo por campo según contrato `contracts/slack-intake-flow.md`, enviar confirmación al completarse
- [ ] T021 [P] [US1] Escribir tests de dominio para `Workflow` en `tests/domain/test_workflow.py`: test de happy path completo con todos los mocks, test de transición inválida de estado

**Checkpoint**: Flujo end-to-end funcional con stub adapter. Solicitante → bot conduce intake → propuesta aparece en `#arch-approvals` → al aprobar → `STUB-{uuid}` queda en storage.

---

## Phase 4: User Story 2 — Gate de aprobación del arquitecto (Priority: P1)

**Goal**: El arquitecto recibe una propuesta estructurada en Slack con botones de acción, puede aprobar/modificar/rechazar, y el workflow reanuda en consecuencia. Cada decisión queda trazada.

**Independent Test**: Recibir una propuesta pre-generada en `#arch-approvals` y verificar que las 3 acciones (aprobar / modificar / rechazar) funcionan, cambian el estado de la solicitud y notifican al solicitante con el mensaje correcto.

- [ ] T022 [US2] Implementar `enviar_propuesta_a_arquitecto(propuesta)` en `robok/infra/notification_adapter.py`: construir mensaje Block Kit con todos los campos de la propuesta, alertas con badges (⚠️ si las hay), y 3 botones de acción según contrato `contracts/slack-approval-interface.md`
- [ ] T023 [US2] Implementar handlers de callbacks de Slack Interactive Components en `main.py`/`robok/infra/notification_adapter.py`: manejar `action_id` de cada botón, abrir el modal correspondiente (observaciones / modificaciones / motivo de rechazo)
- [ ] T024 [US2] Implementar procesamiento de `Decisión` en `robok/domain/workflow.py`: al recibir la decisión del arquitecto, crear entidad `Decisión`, actualizar estado de `Solicitud`, continuar a Ejecutor (si aprobada) o notificar solicitante (si modificaciones/rechazada)
- [ ] T025 [US2] Implementar `notificar_solicitante(solicitud_id, mensaje)` en `robok/infra/notification_adapter.py`: enviar mensajes contextuales al solicitante según el tipo de decisión (aprobada → en ejecución, modificaciones → qué corregir, rechazada → motivo) según contrato
- [ ] T026 [P] [US2] Escribir tests de dominio para el procesamiento de `Decisión` en `tests/domain/test_workflow.py`: test de aprobación → continúa a ejecutor, test de modificaciones → regresa a borrador con observaciones, test de rechazo → cierra como rechazada

**Checkpoint**: Flujo completo end-to-end con gate humano real. Solicitante recibe notificación correcta según la decisión del arquitecto. Trazabilidad completa verificable en storage.

---

## Phase 5: User Story 3 — Historial de solicitudes (Priority: P2)

**Goal**: Un arquitecto puede consultar el historial de solicitudes pasadas y ver el detalle completo de cualquiera de ellas.

**Independent Test**: Procesar 2-3 solicitudes de prueba (completadas y rechazadas), luego consultar el historial via Slack y verificar que cada solicitud muestra estado, actores y eventos correctamente.

- [ ] T027 [US3] Agregar métodos de consulta en `robok/infra/storage_adapter.py`: `listar_solicitudes(limite, estado_filtro)` → lista paginada, `obtener_historial_completo(solicitud_id)` → `Solicitud` + `list[EventoTraza]` ordenados
- [ ] T028 [US3] Implementar slash command `/robok-historial` en `main.py`: responde con listado de las últimas N solicitudes (estado, solicitante, fecha); cada ítem tiene botón "Ver detalle"
- [ ] T029 [US3] Implementar vista de detalle de solicitud en `robok/infra/notification_adapter.py`: al hacer clic en "Ver detalle", mostrar mensaje efímero con todos los pasos del flujo reconstruidos desde `EventoTraza`
- [ ] T030 [P] [US3] Escribir tests de dominio para las queries de historial en `tests/domain/test_storage_queries.py`: test de listado con estados mixtos, test de detalle con eventos completos

**Checkpoint**: El arquitecto puede ver historial completo y navegar al detalle de cualquier solicitud sin salir de Slack.

---

## Phase 6: User Story 4 — Solicitudes con alertas arquitectónicas (Priority: P2)

**Goal**: El validador detecta duplicaciones y stacks no aprobados, y las alertas llegan al arquitecto con contexto suficiente para decidir (no se bloquea automáticamente).

**Independent Test**: Enviar una solicitud con nombre similar a uno existente en el storage y verificar que la propuesta al arquitecto tiene la alerta de duplicado identificando el ID similar. Enviar una con stack inválido y verificar que la alerta identifica cuál stack no está aprobado.

- [ ] T031 [US4] Refinar `ValidatorRole.validar()` en `robok/domain/roles/validator.py`: mejorar lógica de `buscar_registros_similares` para detección por similitud de nombre (distancia de edición o prefijo); asegurar que `ResultadoValidacion` incluye `ids_similares` con contexto del ID encontrado
- [ ] T032 [US4] Validación de stacks en `ValidatorRole`: contrastar cada ítem de `stack_declarado` contra `CriteriosArquitectura.stacks_aprobados`; generar alerta con detalle de cuál stack no está aprobado y sugerencia si hay stack similar aprobado
- [ ] T033 [P] [US4] Completar tests de alertas en `tests/domain/test_validator.py`: test de duplicado con similitud parcial, test de múltiples stacks (algunos válidos, algunos no), test de propuesta con alertas combinadas
- [ ] T034 [US4] Actualizar mensaje Block Kit del arquitecto en `robok/infra/notification_adapter.py`: cuando hay alertas, agregar sección "Requiere atención" con detalle de cada alerta antes de los botones de acción; incluir los `ids_similares` con links si aplica

**Checkpoint**: Solicitudes con alertas se distinguen visualmente en el canal de arquitectura. El arquitecto tiene información suficiente para decidir sin buscar contexto adicional.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Mejoras que afectan múltiples stories. Ejecutar solo cuando todas las stories objetivo del piloto estén completas.

- [ ] T035 [P] Crear `tests/integration/test_flujo_completo.py`: test de integración end-to-end con Slack en modo test y SQLite en memoria — cubre el path completo de US1+US2
- [ ] T036 Manejo de errores transversales en `robok/domain/workflow.py` y adapters: timeouts de LLM, errores de Slack API, fallo de storage — todos deben registrar `EventoTraza` con el error y no dejar solicitudes en estado inconsistente
- [ ] T037 [P] Validar `quickstart.md` ejecutando el flujo de setup completo en entorno limpio y actualizando el doc con correcciones
- [ ] T038 [P] Crear `README.md` a nivel de repo con descripción del proyecto, link al quickstart y los comandos Slack disponibles

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: Sin dependencias — empezar de inmediato
- **Phase 2 (Foundational)**: Depende de Phase 1 — **bloquea todas las stories**
- **Phase 3 (US1)**: Depende de Phase 2 — es el MVP mínimo
- **Phase 4 (US2)**: Depende de Phase 2, integra con componentes de Phase 3
- **Phase 5 (US3)**: Depende de Phase 2, independiente de US1/US2
- **Phase 6 (US4)**: Depende de Phase 3 (refina el Validador de US1)
- **Phase 7 (Polish)**: Depende de todas las stories objetivo completadas

### User Story Dependencies

| Story | Depende de | Puede correr en paralelo con |
|---|---|---|
| US1 (P1) | Phase 2 completada | US3 (si hay dos desarrolladores) |
| US2 (P1) | Phase 2 + componentes de US1 | — |
| US3 (P2) | Phase 2 completada | US1, US4 |
| US4 (P2) | Phase 3 (US1) completada | US3 |

### Within Each Story

1. Tests de dominio (si se incluyen) → antes de implementación
2. Entidades → ports → roles → workflow
3. Roles de dominio → adapters de infra
4. Implementación core → integración Slack

---

## Parallel Opportunities

### Phase 2

```
T006 (models.py) → T007 (ports.py)              [secuencial]
T008 (storage) ─┐
T009 (stub reg) ─┤ → paralelo entre sí
T010 (llm)      ─┤
T011 (slack sk) ─┘
T012 (main.py)                                  [después de T006-T011]
```

### Phase 3 (US1)

```
T013 (IntakeRole impl) ──┐
T014 (IntakeRole tests) ─┤ → paralelo entre sí
T015 (ValidatorRole)   ──┤
T016 (Validator tests) ──┤
T017 (ExecutorRole)    ──┤
T018 (Executor tests)  ──┘
T019 (Workflow)        → secuencial (depende de roles)
T020 (Slack intake)    → secuencial (depende de Workflow)
T021 (Workflow tests)  → paralelo con T020
```

---

## Implementation Strategy

### MVP Mínimo (US1 + US2 solamente)

1. Completar Phase 1: Setup
2. Completar Phase 2: Foundational — **no saltear**
3. Completar Phase 3: US1 — flujo hasta propuesta al arquitecto
4. Completar Phase 4: US2 — gate de aprobación + ejecución
5. **STOP y VALIDAR**: correr flujo end-to-end real con el equipo de arquitectura
6. Si adopción ≥ 1 request real procesado → continuar con US3/US4

### Incrementos posteriores

- **US3**: Agrega visibilidad del historial — bajo riesgo, alto valor para auditoría
- **US4**: Refina alertas — mejora la calidad de las propuestas

---

## Notes

- `[P]` = archivos distintos, sin dependencias incompletas — pueden correr en paralelo
- `[Story]` mapea la tarea a su user story para trazabilidad con el spec
- Tests de dominio usan mocks del `conftest.py` — nunca credenciales reales
- El stub adapter (`REGISTRATION_SYSTEM_URL=stub`) permite validar el flujo completo sin el sistema real
- Commit después de cada task o grupo lógico
- Parar en cada checkpoint de phase para validar de forma independiente
