# Contract: CLI — Flujo de Retomar Solicitud

**Feature**: 002-retomar-solicitud-borrador
**Canal**: CLI local (`run_local.py`)
**Date**: 2026-05-07

---

## Comandos

### Nueva solicitud (comportamiento actual — sin cambios)
```bash
uv run python run_local.py
```

### Retomar — listar borradores y elegir
```bash
uv run python run_local.py --retomar --solicitante <solicitante_id>
```

### Retomar — directo a una solicitud específica
```bash
uv run python run_local.py --retomar --solicitante <solicitante_id> --solicitud-id <uuid>
```

---

## Flujo interactivo — modo listing

```
══════════════════════════════════════════════════════════════
   ROBOK — Retomar Solicitud en Borrador
══════════════════════════════════════════════════════════════

Borradores pendientes para: pablo

  [1] payments-gateway          (creada: 2026-05-06)
      Feedback del arquitecto: "El stack declarado incluye Ruby, usar Python"

  [2] auth-service-interno      (creada: 2026-05-05)
      Sin observaciones del arquitecto.

  [3] Sin nombre aún            (creada: 2026-05-04)
      Sin observaciones del arquitecto.

Seleccioná el número a retomar [1-3]:
```

---

## Flujo interactivo — pantalla de edición

```
──────────────────────────────────────────────────────────────
  EDITANDO SOLICITUD: payments-gateway
──────────────────────────────────────────────────────────────

⚠️  Feedback del arquitecto:
    "El stack declarado incluye Ruby, usar Python"

  Podés modificar cualquier campo. Enter sin texto = sin cambio.

  Tipo [aplicacion]: _
  Nombre propuesto [payments-gateway]: _
  Propósito [Gateway de pagos para el área de finanzas.]: _
  Stack tecnológico [ruby, postgresql] (separados por coma): _
  Dueño técnico [juan.perez]: _
  Área de negocio [finanzas]: _

──────────────────────────────────────────────────────────────

¿Confirmar edición y re-enviar? [s/n]:
```

---

## Flujo interactivo — sin borradores

```
══════════════════════════════════════════════════════════════
   ROBOK — Retomar Solicitud en Borrador
══════════════════════════════════════════════════════════════

No tenés solicitudes en borrador, pablo.
Para iniciar una nueva solicitud: uv run python run_local.py
```

---

## Respuestas de error

| Condición | Mensaje mostrado |
|---|---|
| `--retomar` sin `--solicitante` | `Error: --retomar requiere --solicitante` |
| `--solicitud-id` no existe | `Error: Solicitud no encontrada: <uuid>` |
| Solicitud no en BORRADOR | `Error: La solicitud <uuid> no está en estado borrador` |
| Solicitante no coincide | `Error: La solicitud no pertenece a <solicitante_id>` |
