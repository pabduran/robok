# Contrato: Interfaz de aprobación (Slack — Arquitecto)

**Tipo**: Mensaje Slack con Interactive Components (Block Kit)
**Actor**: Arquitecto aprobador

---

## Mensaje de propuesta al arquitecto

El bot envía un mensaje al canal de arquitectura (ej: `#arch-approvals`) cuando una propuesta está lista para revisión.

### Estructura del mensaje

```
🏗️ *Nueva solicitud de registro arquitectónico*

*Tipo*: Aplicación
*Nombre propuesto*: payments-gateway
*Nombre normalizado*: APP-payments-gateway
*Propósito*: Centraliza los pagos de todas las BUs
*Stack*: Python, FastAPI, PostgreSQL
*Dueño técnico*: @jsmith
*Área*: Finanzas
*Solicitante*: @mlopez

---
*Resultado de validaciones:*
✅ Naming: Cumple convenciones
✅ Dueño técnico: Identificado
✅ Stack: Python ✓ | FastAPI ✓ | PostgreSQL ✓
⚠️ Posible duplicado: APP-payments-core (registrado 2024-03) — revisar si son el mismo dominio

---
[✅ Aprobar]  [✏️ Pedir modificaciones]  [❌ Rechazar]
```

---

## Acciones del arquitecto

### Aprobar

Al hacer clic en "Aprobar", el bot abre un modal con un campo de observaciones (opcional):

```
Observaciones (opcional): ___________________________

[Confirmar aprobación]
```

Al confirmar, el workflow reanuda hacia el Ejecutor.

### Pedir modificaciones

Al hacer clic en "Pedir modificaciones", el bot abre un modal:

```
¿Qué debe corregir el solicitante?

___________________________

[Enviar]
```

Al confirmar, el bot notifica al solicitante con las observaciones y vuelve el estado a `borrador`.

### Rechazar

Al hacer clic en "Rechazar", el bot abre un modal con campo de motivo (obligatorio):

```
Motivo del rechazo (requerido): ___________________________

[Confirmar rechazo]
```

Al confirmar, el workflow cierra la solicitud como `rechazada` y notifica al solicitante.

---

## Notificación al solicitante post-decisión

### Si aprobada

```
✅ Tu solicitud *APP-payments-gateway* fue aprobada.
El ID está siendo registrado en el sistema. Te aviso cuando esté listo.
```

### Si completada (ID disponible)

```
🎉 Tu ID está listo: *APP-payments-gateway*
Ya está disponible en el sistema de registro. Podés usarlo para crear repos, configurar infra y observabilidad.
```

### Si modificaciones requeridas

```
✏️ Tu solicitud necesita algunos ajustes antes de continuar.

*Observaciones del equipo de arquitectura:*
"El nombre es demasiado genérico — incluí el área de negocio en el nombre (ej: finanzas-payments-gateway)"

Respondé en este hilo para retomar el proceso.
```

### Si rechazada

```
❌ Tu solicitud fue rechazada.

*Motivo:*
"Ya existe APP-payments-core que cubre este dominio. Coordiná con @jpérez para reusar ese ID."

Si tenés dudas, contactá al equipo de arquitectura.
```

---

## Propiedades de trazabilidad

Cada interacción en Slack (clic en botón, submit de modal) genera un `EventoTraza` con:
- `rol`: `"aprobador"`
- `accion`: `"aprobacion_recibida"` / `"modificacion_solicitada"` / `"rechazo_recibido"`
- `payload`: `{"arquitecto_id": "U0123ABC", "observaciones": "...", "timestamp": "..."}`
