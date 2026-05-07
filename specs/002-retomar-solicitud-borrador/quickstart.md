# Quickstart: Probar Retomar Solicitud en CLI local

**Feature**: 002-retomar-solicitud-borrador
**Prerequisito**: Tener `robok.db` con al menos una solicitud en estado `borrador`

---

## 1. Crear una solicitud que termine en borrador

Corriendo el flujo normal hasta que el arquitecto pida modificaciones:

```bash
uv run python run_local.py
```

Completar los campos. Cuando aparezca la propuesta, elegir `[m] Pedir modificaciones`.
La solicitud quedará en estado `BORRADOR`.

---

## 2. Listar borradores y retomar

```bash
uv run python run_local.py --retomar --solicitante usuario-local
```

Aparecerá la lista de borradores. Seleccionar el número, editar los campos que corresponda
(Enter sin texto para mantener el valor actual), confirmar.

El flujo de registro se reiniciará desde el inicio (intake → validación → aprobación).

---

## 3. Retomar directo con ID conocido

```bash
# Primero, obtener el ID de la solicitud de la salida del paso 1
uv run python run_local.py --retomar --solicitante usuario-local --solicitud-id <uuid>
```

---

## 4. Verificar trazabilidad

Confirmar que el historial completo queda bajo el mismo ID:

```python
from robok.infra.storage_adapter import SQLiteStorageAdapter
storage = SQLiteStorageAdapter("sqlite:///./robok.db", "robok/criteria")
solicitud, eventos = storage.obtener_historial_completo("<uuid>")
for e in eventos:
    print(f"{e.timestamp} [{e.rol}] {e.accion}")
```

Se deberían ver:
- `[intake] solicitud_normalizada` (primer ciclo)
- `[validador] propuesta_generada` (primer ciclo)
- `[aprobador] decision_modificar` (con el feedback)
- `[editor] solicitud_editada` (con antes/después)
- `[intake] solicitud_normalizada` (segundo ciclo)
- ... y así hasta completarse o rechazarse

---

## Troubleshooting

**"No tenés solicitudes en borrador"**: La solicitud puede haber sido rechazada (estado terminal) o completada. Crear una nueva y pedir modificaciones.

**"La solicitud no pertenece a usuario-local"**: El campo `solicitante` de la solicitud en DB no coincide. Verificar con qué usuario se creó originalmente.
