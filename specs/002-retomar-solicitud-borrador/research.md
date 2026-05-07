# Research: Retomar Solicitud en Borrador

**Feature**: 002-retomar-solicitud-borrador
**Date**: 2026-05-07
**Status**: Completo — sin incógnitas pendientes

---

## Contexto

Esta feature es una extensión del sistema existente (001-registro-arquitectonico). No hay dependencias externas nuevas ni patrones desconocidos. Todo lo necesario ya existe en el codebase — se trata de identificar dónde encajan las piezas nuevas.

---

## Decisiones Técnicas

### D-001: Implementación de `listar_borradores_de_solicitante`

- **Decisión**: SQL directo con filtro `WHERE solicitante = :s AND estado = 'borrador'`
- **Rationale**: El schema ya tiene la columna `solicitante TEXT NOT NULL` indexada implícitamente. El método `listar_solicitudes` existente es el patrón exacto a seguir — mismo conector SQLAlchemy, mismo `_row_to_solicitud`.
- **Alternativas consideradas**: ORM filters, view SQL — descartadas por complejidad innecesaria para SQLite en MVP
- **Impacto en schema**: Ninguno. No se requiere migración.

### D-002: Implementación de `solicitar_edicion` en CLI

- **Decisión**: Prompts interactivos `input()` mostrando `[valor actual]` como hint. Enter sin texto = sin cambio. Retorna dict solo con los campos que el usuario modificó.
- **Rationale**: Patrón establecido en `CLINotificationAdapter` — `solicitar_decision` usa el mismo `input()` pattern. Sin librerías nuevas.
- **Campos editables**: `tipo`, `nombre_propuesto`, `proposito`, `stack_declarado`, `dueno_tecnico`, `area_negocio`
- **Stack editing**: Se muestra como lista separada por coma; si el usuario escribe algo nuevo, reemplaza el stack completo.

### D-003: Recuperación del feedback del arquitecto

- **Decisión**: Usar `obtener_historial_completo()` existente y buscar el último `EventoTraza` con `rol="aprobador"` y `accion="decision_modificar"` en el campo `payload["observaciones"]`.
- **Rationale**: Reutiliza método existente sin agregar uno nuevo al port.
- **Caso sin feedback**: Si no hay evento `decision_modificar` (borrador abandonado en intake), `feedback_previo = ""` y el CLI muestra "Sin observaciones del arquitecto".

### D-004: Orden de registro de trazas en EditorRole

- **Decisión**: `edicion_iniciada` y `solicitud_editada` se registran ambos dentro de `EditorRole.procesar()`, que se llama DESPUÉS de que `solicitar_edicion` retorna.
- **Rationale**: Evita trazas colgadas. Si el usuario abandona durante `solicitar_edicion`, `EditorRole.procesar()` nunca se invoca.
- **Caso sin cambios**: Si `campos_editados` es vacío, se registra `accion="solicitud_sin_cambios"` y el flujo continúa.

### D-005: Integración en run_local.py

- **Decisión**: `argparse` con flag `--retomar`, `--solicitante` (obligatorio en modo retomar), `--solicitud-id` (opcional).
- **Rationale**: Backward compatible. Sin `--retomar`, el comportamiento actual (nueva solicitud) queda intacto.
- **Sin autenticación**: En CLI, el sistema confía en el `--solicitante` provisto. Es solo para pruebas locales.
