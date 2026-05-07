# Implementation Plan: Retomar Solicitud en Borrador

**Branch**: `002-retomar-solicitud-borrador` | **Date**: 2026-05-07 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/002-retomar-solicitud-borrador/spec.md`

---

## Summary

El solicitante puede retomar y editar una solicitud existente en estado `BORRADOR` — tanto desde el DM de notificación del arquitecto como via comando explícito — en lugar de crear una nueva desde cero. La edición se registra con trazabilidad completa (antes/después por campo) bajo el mismo `solicitud_id`, y el flujo de registro se reinicia completamente sobre la solicitud editada.

**Enfoque técnico**: Nuevo `EditorRole` en `domain/roles/editor.py`, método `retomar_solicitud` en `Workflow`, dos métodos nuevos en los ports (`StoragePort.listar_borradores_de_solicitante`, `NotificationPort.solicitar_edicion`), y sus implementaciones en los adapters CLI/SQLite existentes. No hay nuevos estados ni cambios al modelo de datos.

---

## Technical Context

**Language/Version**: Python 3.11+ (cpython-3.14.5rc1 en el entorno local)
**Primary Dependencies**: SQLAlchemy (SQLite), dataclasses (stdlib), pytest
**Storage**: SQLite vía SQLAlchemy — `robok.db` existente, sin migraciones de schema necesarias
**Testing**: pytest — patrón existente en `tests/domain/`
**Target Platform**: Linux local (CLI de pruebas) + futuro Slack bot
**Project Type**: CLI tool (MVP local) + agente conversacional
**Performance Goals**: No crítico — MVP de equipo pequeño
**Constraints**: Sin dependencias nuevas; la regla `domain/` nunca importa de `infra/` se mantiene sin excepción
**Scale/Scope**: Equipo de arquitectura — volumen bajo, calidad alta

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Estado | Evidencia |
|---|---|---|
| I. Construir sobre dolor real | ✅ PASA | El dolor documentado: el solicitante rehace todo desde cero cuando el arquitecto pide cambios |
| II. Roles explícitos | ✅ PASA | `EditorRole` tiene responsabilidad única: aplicar ediciones y registrar traza |
| III. Humano en puntos críticos | ✅ PASA | El gate del arquitecto se mantiene intacto; el solicitante solo edita su propia solicitud |
| IV. Trazabilidad desde el inicio | ✅ PASA | `EventoTraza` con `antes/después` por campo modificado, bajo el mismo `solicitud_id` |
| V. Acoplamiento honesto | ✅ PASA | Dos métodos nuevos en ports existentes, sin abstracciones nuevas |
| VI. Diseñar para 12 meses | ✅ PASA | Scope mínimo; extensible a Slack sin cambios en el dominio |
| VII. Visibilidad para líderes | ✅ PASA | Trazabilidad completa del ciclo de modificación — auditable |

**Resultado**: Sin violaciones. No se requiere Complexity Tracking.

**Re-check post-diseño (Phase 1)**: Confirmado. `data-model.md` no agrega entidades nuevas ni abstracciones innecesarias.

---

## Project Structure

### Documentation (this feature)

```text
specs/002-retomar-solicitud-borrador/
├── plan.md              ← este archivo
├── research.md          ← Phase 0 (decisiones técnicas confirmadas)
├── data-model.md        ← Phase 1 (cambios en ports, sin nuevas entidades)
├── quickstart.md        ← Phase 1 (cómo testear retomar en CLI local)
├── contracts/
│   └── cli-retomar-flow.md    ← Phase 1 (contrato del comando retomar)
└── tasks.md             ← Phase 2 (/speckit-tasks, NO creado aquí)
```

### Source Code (repository root)

```text
robok/
├── domain/
│   ├── models.py                     (sin cambios)
│   ├── ports.py                      (+ listar_borradores_de_solicitante, + solicitar_edicion)
│   ├── workflow.py                   (+ SolicitudNoRetomable, + retomar_solicitud)
│   └── roles/
│       ├── intake.py                 (sin cambios)
│       ├── validator.py              (sin cambios)
│       ├── executor.py               (sin cambios)
│       └── editor.py                 (NUEVO — EditorRole)
├── infra/
│   ├── storage_adapter.py            (+ listar_borradores_de_solicitante)
│   └── cli_notification_adapter.py  (+ solicitar_edicion)
└── __init__.py

run_local.py                          (+ modo retomar con --solicitante y --solicitud-id)

tests/
└── domain/
    ├── conftest.py                   (sin cambios)
    ├── test_executor.py              (sin cambios)
    ├── test_editor.py                (NUEVO)
    └── test_workflow_retomar.py      (NUEVO)
```

---

## Phase 0: Research

### Decisión 1 — Método `listar_borradores_de_solicitante` en SQLiteStorageAdapter

**Decisión**: Query SQL directa, mismo patrón que `listar_solicitudes` existente.

```python
def listar_borradores_de_solicitante(self, solicitante_id: str) -> list[Solicitud]:
    with self._engine.connect() as conn:
        rows = conn.execute(
            text("SELECT * FROM solicitudes WHERE solicitante = :s AND estado = 'borrador' ORDER BY creada_en DESC"),
            {"s": solicitante_id},
        ).fetchall()
    return [self._row_to_solicitud(r) for r in rows]
```

**Rationale**: El schema ya tiene `solicitante TEXT NOT NULL` y un índice en `estado`. Sin ORM adicional, sin abstracción nueva.
**Alternativas descartadas**: ORM filters (más dependencias), stored procedures (overkill para SQLite).

---

### Decisión 2 — Método `solicitar_edicion` en CLINotificationAdapter

**Decisión**: Prompts interactivos mostrando valor actual entre corchetes, mismo patrón que `solicitar_decision`.

```python
def solicitar_edicion(self, solicitud: Solicitud, feedback_previo: str) -> dict:
    # Muestra feedback del arquitecto si existe
    # Para cada campo: muestra valor actual, acepta nuevo (Enter = sin cambio)
    # Retorna dict solo con los campos que el usuario modificó
```

**Rationale**: Patrón establecido en el adapter. Sin librerías nuevas. Enter para omitir es estándar en CLI tools.
**Alternativas descartadas**: `questionary`/`rich` (nueva dependencia), modal (solo Slack).

---

### Decisión 3 — Recuperación del feedback del arquitecto

**Decisión**: Al llamar `retomar_solicitud`, el Workflow recupera el historial completo vía `storage.obtener_historial_completo()` (método ya existente) y busca el último `EventoTraza` con `rol="aprobador"` y `accion="decision_modificar"`. Si no hay ninguno, `feedback_previo = ""`.

**Rationale**: `obtener_historial_completo` ya existe y retorna todos los eventos. No hay método nuevo en el port.
**Alternativas descartadas**: Nuevo método `obtener_ultimo_feedback` (más código, misma información).

---

### Decisión 4 — `EditorRole`: cuándo registrar el evento `edicion_iniciada`

**Decisión**: `edicion_iniciada` se registra DENTRO de `EditorRole.procesar()`, después de recibir `campos_editados`. No se registra antes de que el solicitante confirme, porque `solicitar_edicion` (en el adapter) es quien recopila los datos — si el usuario abandona ahí, `EditorRole` nunca se llama y no hay traza colgada.

**Rationale**: El flujo es: Workflow llama `notifications.solicitar_edicion()` → recibe `campos_editados` → llama `EditorRole.procesar()`. El abandono ocurre antes de que EditorRole entre en juego.
**Alternativas descartadas**: Registrar `edicion_iniciada` en el Workflow antes de `solicitar_edicion` (crearía trazas colgadas si el usuario abandona).

---

### Decisión 5 — Argumentos del CLI para `retomar`

**Decisión**: `run_local.py` acepta un segundo modo de operación. Si se llama sin args, comportamiento actual (nueva solicitud). Con `--retomar`, entra al modo retomar. En ese modo, pide `--solicitante` (quien retoma) y opcionalmente `--solicitud-id` (si se omite, lista los borradores del solicitante).

```bash
# Nueva solicitud (comportamiento actual)
uv run python run_local.py

# Retomar — lista borradores y elige
uv run python run_local.py --retomar --solicitante pablo

# Retomar — directo a una solicitud específica
uv run python run_local.py --retomar --solicitante pablo --solicitud-id <uuid>
```

**Rationale**: Backward compatible, sin cambios al flujo existente. `argparse` ya está en stdlib.
**Alternativas descartadas**: Sub-comandos separados (cambio mayor al CLI), env vars (menos explícito).

---

## Phase 1: Design & Contracts

### data-model.md

Ver `data-model.md` generado. Resumen: no hay nuevas entidades. Los cambios son en los ports (dos métodos abstractos nuevos) y en el Workflow (un método nuevo). El modelo de datos SQLite no cambia.

### contracts/

Ver `contracts/cli-retomar-flow.md` generado.

### quickstart.md

Ver `quickstart.md` generado.

---

## Implementation Sequence

El orden de implementación garantiza que el dominio esté completo antes de tocar infra o CLI, y que los tests se escriban antes de la implementación (TDD).

```
1. domain/ports.py          — declarar los dos métodos abstractos nuevos
2. domain/roles/editor.py   — EditorRole (testeable de forma aislada)
3. domain/workflow.py       — SolicitudNoRetomable + retomar_solicitud
4. tests/domain/test_editor.py         — tests del EditorRole
5. tests/domain/test_workflow_retomar.py — tests del Workflow
6. infra/storage_adapter.py  — listar_borradores_de_solicitante
7. infra/cli_notification_adapter.py — solicitar_edicion
8. run_local.py              — modo --retomar
```

Los tests (pasos 4-5) se escriben con mocks de los ports — exactamente igual que los tests existentes en `tests/domain/`.
