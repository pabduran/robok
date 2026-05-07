# Design: Retomar Solicitud en Borrador

**Fecha:** 2026-05-07
**Feature:** 002 — Retomar y editar una solicitud en estado borrador
**Estado:** Aprobado para implementación

---

## Problema

Cuando el arquitecto pide modificaciones, la solicitud queda en `BORRADOR` con el feedback registrado en la traza. Hoy el solicitante debe iniciar una solicitud completamente nueva con `@robok registrar`, perdiendo el contexto previo y creando ruido en el historial.

El sistema ya tiene todo lo necesario: el ID del solicitante, el ID de la solicitud, el feedback del arquitecto en los `EventoTraza`. Solo falta exponer ese dato como un caso de uso navegable.

---

## Solución

Nuevo caso de uso: **"Retomar solicitud en borrador"**. El solicitante puede editar su solicitud existente (en estado `BORRADOR`) en lugar de crear una nueva. El flujo completo se reinicia desde el inicio (intake → validación → aprobación → ejecución) sobre la misma solicitud, preservando todo el historial bajo el mismo `solicitud_id`.

---

## Puntos de entrada

**A — Botón en el DM de notificación:**
El mensaje de "tu solicitud requiere modificaciones" incluye un botón "✏️ Editar ahora". El adapter extrae la `solicitud_id` del mensaje y llama directamente a `workflow.retomar_solicitud(solicitud_id, solicitante_id)`.

**B — Comando explícito:**
El solicitante corre `@robok editar`. El adapter consulta `storage.listar_borradores_de_solicitante(solicitante_id)`, presenta la lista, y con la opción elegida llama al mismo método del Workflow.

Ambos puntos convergen en `Workflow.retomar_solicitud()`.

---

## Flujo de `retomar_solicitud`

```
retomar_solicitud(solicitud_id, solicitante_id)
  │
  ├─ Cargar solicitud del storage
  ├─ Validar: estado == BORRADOR y solicitud.solicitante == solicitante_id
  │   └─ Si no: raise SolicitudNoRetomable
  │
  ├─ Recuperar feedback del arquitecto
  │   └─ Último EventoTraza(rol="aprobador", accion="decision_modificar")
  │
  ├─ notifications.solicitar_edicion(solicitud, feedback_previo)
  │   └─ Adapter muestra campos actuales + feedback destacado
  │   └─ Retorna dict con campos modificados por el solicitante
  │
  ├─ EditorRole.procesar(solicitud, campos_editados, solicitante_id, storage)
  │   └─ Aplica cambios al solicitud
  │   └─ Registra EventoTraza(rol="editor", accion="solicitud_editada", payload=antes/después)
  │
  └─ _ejecutar_flujo(solicitud)
      └─ IntakeRole → ValidatorRole → gate humano → ExecutorRole
```

La solicitud permanece en `BORRADOR` durante toda la edición. `IntakeRole` es quien transiciona a `EN_VALIDACION`, como en cualquier flujo normal.

---

## Componentes nuevos

### `EditorRole` — `robok/domain/roles/editor.py`

Responsabilidad: aplicar los campos editados a la solicitud y registrar la traza del cambio.

```python
class EditorRole:
    def procesar(
        self,
        solicitud: Solicitud,
        campos_editados: dict,
        solicitante_id: str,
        storage: StoragePort,
    ) -> Solicitud:
        # Verifica ownership
        # Aplica solo los campos presentes en campos_editados
        # Registra EventoTraza(rol="editor", accion="solicitud_editada",
        #   payload={"campos_modificados": {campo: {"antes": v1, "despues": v2}}})
        # Si campos_editados vacío: registra accion="solicitud_sin_cambios"
        # Retorna solicitud actualizada (sigue en BORRADOR)
```

No normaliza campos — eso es responsabilidad de `IntakeRole` en el siguiente paso.

---

## Cambios en componentes existentes

### `StoragePort` — 1 método nuevo

```python
def listar_borradores_de_solicitante(self, solicitante_id: str) -> list[Solicitud]: ...
```

Filtra solicitudes por `solicitante` y `estado == BORRADOR`. Usado por el punto de entrada del comando `@robok editar`.

### `NotificationPort` — 1 método nuevo

```python
def solicitar_edicion(self, solicitud: Solicitud, feedback_previo: str) -> dict: ...
```

Presenta al solicitante los campos actuales de la solicitud con el feedback del arquitecto como contexto destacado. Retorna un dict con los campos que el solicitante decidió modificar. En CLI: prompts secuenciales mostrando valor actual. En Slack: modal con campos pre-llenados y feedback visible.

### `Workflow` — 1 método nuevo + 1 excepción nueva

```python
class SolicitudNoRetomable(Exception):
    """La solicitud no está en BORRADOR o no pertenece al solicitante."""

def retomar_solicitud(self, solicitud_id: str, solicitante_id: str) -> str:
    """Carga el borrador, conduce la edición y reinicia el flujo completo.

    Retorna el ID registrado.
    Lanza SolicitudNoRetomable si la solicitud no es editable.
    """
```

---

## Sin cambios en

- `IntakeRole`, `ValidatorRole`, `ExecutorRole`
- `models.py` — no hay estados nuevos, no cambian `TRANSICIONES_VALIDAS`
- Toda la lógica de aprobación y ejecución existente

---

## Trazabilidad

Dos eventos nuevos bajo `rol="editor"`:

```python
# Al iniciar la edición
EventoTraza(
    solicitud_id=solicitud_id,
    rol="editor",
    accion="edicion_iniciada",
    payload={"solicitante": solicitante_id},
)

# Al aplicar los cambios
EventoTraza(
    solicitud_id=solicitud_id,
    rol="editor",
    accion="solicitud_editada",
    payload={
        "campos_modificados": {
            "nombre_propuesto": {"antes": "my app", "despues": "payments-service"},
            "stack_declarado": {"antes": ["ruby"], "despues": ["python", "fastapi"]},
        }
    },
)
```

El historial completo de una solicitud retomada queda legible bajo el mismo `solicitud_id`: flujo original → decisión de modificar → edición del solicitante (con antes/después) → nuevo ciclo completo.

---

## Manejo de errores

| Caso | Comportamiento |
|---|---|
| `solicitud.estado != BORRADOR` | `raise SolicitudNoRetomable` |
| `solicitud.solicitante != solicitante_id` | `raise SolicitudNoRetomable` |
| No hay borradores del solicitante | `listar_borradores_de_solicitante` retorna `[]`; el adapter notifica "No tienes solicitudes pendientes" |
| Solicitante no modifica nada | `campos_editados = {}`; `EditorRole` registra `accion="solicitud_sin_cambios"`; el flujo continúa igual |

---

## Lo que esto NO incluye

- Nuevo estado en el modelo (`BORRADOR` existente es suficiente)
- Edición parcial por campo específico señalado por el arquitecto (el solicitante puede editar todo; el feedback es contexto, no restricción)
- Límite de veces que una solicitud puede ser retomada (no hay límite en el MVP)
- Expiración de borradores (fuera de scope de esta feature)
