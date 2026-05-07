# Data Model: Retomar Solicitud en Borrador

**Feature**: 002-retomar-solicitud-borrador
**Date**: 2026-05-07

---

## Resumen

Esta feature no agrega entidades nuevas ni modifica el schema de base de datos. Los cambios son exclusivamente en los **ports** (interfaces abstractas) y en la lógica del Workflow.

---

## Entidades existentes — sin cambios

| Entidad | Relevante para esta feature | Notas |
|---|---|---|
| `Solicitud` | Sí — es el objeto central | Sin campos nuevos. `estado = BORRADOR` es la condición de retomabilidad |
| `EventoTraza` | Sí — registro de ediciones | Se usan dos nuevas acciones: `solicitud_editada`, `solicitud_sin_cambios` |
| `Decision` | No — no se genera en esta feature | El arquitecto vuelve a ver la propuesta en el siguiente ciclo |
| `Propuesta` | No — se genera en el siguiente ciclo | |
| `CriteriosArquitectura` | No | |

---

## Cambios en `StoragePort`

```python
# NUEVO método abstracto
@abstractmethod
def listar_borradores_de_solicitante(self, solicitante_id: str) -> list[Solicitud]:
    """Retorna todas las solicitudes en BORRADOR del solicitante, ordenadas por creada_en DESC."""
```

**Implementación en `SQLiteStorageAdapter`**:
```sql
SELECT * FROM solicitudes
WHERE solicitante = :solicitante_id AND estado = 'borrador'
ORDER BY creada_en DESC
```

---

## Cambios en `NotificationPort`

```python
# NUEVO método abstracto
@abstractmethod
def solicitar_edicion(self, solicitud: Solicitud, feedback_previo: str) -> dict:
    """Presenta los campos actuales + feedback al solicitante y retorna los campos modificados.

    feedback_previo: observaciones del arquitecto del último ciclo.
                     Cadena vacía si el borrador no pasó por aprobación.

    Retorna dict con subset de campos de Solicitud que el solicitante modificó.
    Claves posibles: tipo, nombre_propuesto, proposito, stack_declarado,
                     dueno_tecnico, area_negocio.
    Campos no modificados (Enter sin valor) NO aparecen en el dict.
    """
```

---

## Cambios en `Workflow`

```python
# NUEVA excepción
class SolicitudNoRetomable(Exception):
    """La solicitud no está en BORRADOR o no pertenece al solicitante indicado."""

# NUEVO método
def retomar_solicitud(self, solicitud_id: str, solicitante_id: str) -> str:
    """Carga el borrador, conduce la edición interactiva y reinicia el flujo completo.

    Retorna el ID registrado (mismo que procesar_solicitud).
    Lanza SolicitudNoRetomable si el estado no es BORRADOR o el solicitante no coincide.
    Lanza SolicitudRechazada o SolicitudRequiereModificaciones según la decisión del arquitecto.
    """
```

---

## Nuevos eventos de traza

| `rol` | `accion` | `payload` | Cuándo |
|---|---|---|---|
| `editor` | `solicitud_editada` | `{campos_modificados: {campo: {antes, despues}}}` | El solicitante modifica al menos un campo |
| `editor` | `solicitud_sin_cambios` | `{}` | El solicitante confirma sin modificar nada |

**Ejemplo de payload `solicitud_editada`**:
```json
{
  "campos_modificados": {
    "nombre_propuesto": {"antes": "my-app", "despues": "payments-service"},
    "stack_declarado": {"antes": ["ruby"], "despues": ["python", "fastapi"]}
  }
}
```

---

## Schema SQL — sin cambios

El schema existente soporta esta feature sin modificaciones:
- `solicitudes.solicitante TEXT NOT NULL` — ya existe, permite filtrar por solicitante
- `solicitudes.estado TEXT NOT NULL` — ya existe, permite filtrar por `'borrador'`
- `eventos_traza` — ya existe, almacena los nuevos eventos `rol="editor"`

No se requieren migraciones.
