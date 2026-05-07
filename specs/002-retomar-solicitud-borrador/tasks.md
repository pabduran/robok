# Tasks: Retomar Solicitud en Borrador

**Input**: Design documents from `/specs/002-retomar-solicitud-borrador/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅

**User Stories**:
- **US1 (P1)**: Solicitante retoma su solicitud desde el DM / `--solicitud-id` directo
- **US2 (P1)**: Solicitante busca y retoma via comando con listing interactivo

---

## Phase 1: Foundational (Blocking Prerequisites)

**Purpose**: Las piezas del dominio que bloquean ambas user stories. Sin estas, nada puede avanzar.

**⚠️ CRÍTICO**: Completar esta fase antes de iniciar cualquier user story.

- [ ] T001 Añadir `listar_borradores_de_solicitante` a `StoragePort` y `solicitar_edicion` a `NotificationPort` en `robok/domain/ports.py`
- [ ] T002 Crear `EditorRole` en `robok/domain/roles/editor.py` con: verificación de ownership, aplicación de campos editados, registro de `EventoTraza` con payload antes/después, manejo del caso sin cambios
- [ ] T003 Añadir `SolicitudNoRetomable` y método `retomar_solicitud(solicitud_id, solicitante_id)` a `robok/domain/workflow.py` — recupera borrador, valida estado y ownership, obtiene feedback del historial, orquesta `solicitar_edicion` → `EditorRole` → `_ejecutar_flujo`
- [ ] T004 [P] Implementar `solicitar_edicion` en `robok/infra/cli_notification_adapter.py` — muestra feedback del arquitecto si existe, prompt por campo con valor actual entre corchetes, Enter sin texto = sin cambio, retorna dict solo con campos modificados

**Checkpoint**: Domain completo — `EditorRole` y `Workflow.retomar_solicitud` son invocables. Tests pueden escribirse.

---

## Phase 2: User Story 1 — Retomar desde DM / solicitud-id directo (P1) 🎯 MVP

**Goal**: El solicitante puede retomar una solicitud con ID conocido usando `--retomar --solicitante X --solicitud-id UUID`. Cubre el caso del botón del DM (en CLI, el ID se muestra en el mensaje de modificaciones).

**Independent Test**: Crear una solicitud → llegar a BORRADOR via "pedir modificaciones" → correr `uv run python run_local.py --retomar --solicitante usuario-local --solicitud-id <uuid>` → editar campos → verificar que el flujo completo corre bajo el mismo `solicitud_id`.

- [ ] T005 [P] [US1] Escribir tests unitarios de `EditorRole` en `tests/domain/test_editor.py`: caso campos modificados (verifica payload antes/después), caso sin cambios (verifica accion=solicitud_sin_cambios), caso ownership incorrecto (verifica excepción)
- [ ] T006 [P] [US1] Escribir tests de `Workflow.retomar_solicitud` en `tests/domain/test_workflow_retomar.py`: caso BORRADOR válido (verifica que _ejecutar_flujo se llama), caso estado no BORRADOR (verifica SolicitudNoRetomable), caso solicitante no coincide (verifica SolicitudNoRetomable)
- [ ] T007 [US1] Añadir argparse a `run_local.py` con flags `--retomar`, `--solicitante`, `--solicitud-id`; implementar modo directo que llama `workflow.retomar_solicitud(solicitud_id, solicitante_id)`; actualizar mensaje de `SolicitudRequiereModificaciones` para mostrar el `solicitud_id` prominentemente

**Checkpoint**: US1 funcional — retomar con ID directo funciona end-to-end en CLI.

---

## Phase 3: User Story 2 — Retomar via comando con listing (P1)

**Goal**: El solicitante corre `--retomar --solicitante X` sin ID, ve la lista de todos sus borradores con feedback del arquitecto (o "Sin observaciones" si no hay), elige uno, y entra al flujo de edición.

**Independent Test**: Con uno o más borradores en DB para `usuario-local` → correr `uv run python run_local.py --retomar --solicitante usuario-local` → verificar que aparecen todos los borradores del solicitante (con y sin feedback), elegir uno, completar edición.

- [ ] T008 [US2] Implementar `listar_borradores_de_solicitante` en `robok/infra/storage_adapter.py` — query SQL `WHERE solicitante = :s AND estado = 'borrador' ORDER BY creada_en DESC`, usando `_row_to_solicitud` existente
- [ ] T009 [US2] Añadir modo listing a `run_local.py` — cuando `--retomar` viene sin `--solicitud-id`: llama `storage.listar_borradores_de_solicitante`, muestra lista numerada con nombre/fecha/feedback (o "Sin observaciones"), el usuario elige número, llama `workflow.retomar_solicitud(solicitud_id_elegido, solicitante_id)`; si lista vacía, muestra mensaje "No tenés solicitudes en borrador" y sugiere `run_local.py` para nueva solicitud

**Checkpoint**: US2 funcional — listing + retomar via número funciona end-to-end en CLI.

---

## Phase 4: Polish & Verificación

**Purpose**: Validación end-to-end del flujo completo.

- [ ] T010 [P] Ejecutar quickstart.md completo: crear solicitud → llegar a BORRADOR → retomar via `--solicitud-id` (US1) → verificar trazabilidad con `obtener_historial_completo`
- [ ] T011 [P] Ejecutar quickstart.md completo: crear solicitud → llegar a BORRADOR → retomar via listing (US2) → verificar que el listing muestra ambos tipos de borrador (con y sin feedback)

---

## Dependencies & Execution Order

### Dependencias entre fases

- **Foundational (Phase 1)**: Sin dependencias — iniciar de inmediato
- **US1 (Phase 2)**: Depende de que T001–T004 estén completos
- **US2 (Phase 3)**: Depende de T001–T004; T009 depende de T008
- **Polish (Phase 4)**: Depende de US1 y US2 completos

### Dependencias dentro de Phase 1

```
T001 (ports)
  ├── T002 (EditorRole — necesita StoragePort)
  │     └── T003 (Workflow — necesita EditorRole)
  └── T004 [P] (CLIAdapter — necesita NotificationPort, independiente de T002/T003)
```

### Dependencias dentro de Phase 2

- T005 y T006 son [P] — pueden escribirse en paralelo (archivos distintos)
- T007 depende de que T003 esté completo (llama a `retomar_solicitud`)

### Dependencias dentro de Phase 3

- T008 puede empezar en paralelo con Phase 2 (distinto archivo)
- T009 depende de T008

---

## Parallel Opportunities

```bash
# Phase 1 — T004 en paralelo con T002/T003:
Task: T002 "Crear EditorRole en robok/domain/roles/editor.py"
Task: T004 "Implementar solicitar_edicion en robok/infra/cli_notification_adapter.py"

# Phase 2 — Tests en paralelo:
Task: T005 "Tests unitarios de EditorRole en tests/domain/test_editor.py"
Task: T006 "Tests de Workflow.retomar_solicitud en tests/domain/test_workflow_retomar.py"

# Phase 3 — T008 en paralelo con Phase 2:
Task: T008 "Implementar listar_borradores_de_solicitante en robok/infra/storage_adapter.py"

# Phase 4 — ambas verificaciones en paralelo:
Task: T010 "Quickstart US1 — retomar via --solicitud-id"
Task: T011 "Quickstart US2 — retomar via listing"
```

---

## Implementation Strategy

### MVP (US1 solamente)

1. Completar Phase 1 (T001–T004)
2. Completar Phase 2 (T005–T007)
3. **STOP y VALIDAR**: `uv run python run_local.py --retomar --solicitante usuario-local --solicitud-id <uuid>` funciona end-to-end
4. Si OK, continuar con US2

### Entrega incremental

1. Foundation ready (Phase 1) → dominio completo, tests escribibles
2. US1 completa → retomar con ID directo funciona → demo
3. US2 completa → listing interactivo funciona → demo
4. Polish → verificación end-to-end de ambos flujos

---

## Notes

- `[P]` = archivos distintos, sin dependencias entre sí — pueden correr en paralelo
- `[US1]`/`[US2]` = a qué user story pertenece la tarea
- El schema SQL no cambia — no hay migraciones
- La regla `domain/` nunca importa de `infra/` se mantiene en todos los tasks
- Commits recomendados: al completar cada tarea o checkpoint de fase
