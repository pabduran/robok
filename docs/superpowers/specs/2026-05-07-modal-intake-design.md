# Modal Intake — Diseño

**Fecha:** 2026-05-07
**Feature:** Reemplazar el intake conversacional por un modal de Slack

---

## Contexto

El flujo de intake actual le hace preguntas al usuario una por una a través del chat de Slack. Esto genera ruido en el canal y una experiencia más lenta que mostrar todos los campos de una vez. El patrón de modal ya existe en el proyecto para el flujo de "retomar solicitud en borrador" (`_modal_editar_solicitud` en `main.py`) y puede reutilizarse directamente para el intake inicial.

---

## Objetivo

Reemplazar el flujo conversacional campo a campo por un modal de Slack que muestre todos los campos de la solicitud de una vez. El modal se abre desde dos triggers: mención al bot con "registrar" y el nuevo slash command `/robok-registrar`.

---

## Flujo

Los modals de Slack requieren un `trigger_id`, que solo está disponible en eventos interactivos (button clicks, slash commands). Los eventos `app_mention` no lo incluyen, por lo que la mención responde con un botón que abre el modal.

```
Usuario                    main.py                      SlackNotificationAdapter
   │                          │                                │
   ├─ @ROBOK registrar ──────►│                                │
   │                          │  say(botón "Iniciar registro") │
   │◄─────────────────────────│                                │
   │  [click botón] ─────────►│  robok_abrir_nueva_solicitud   │
   │                          │  views_open(modal vacío)       │
   │◄────────────────────────►│                                │
   │                          │                                │
   ├─ /robok-registrar ──────►│                                │
   │                          │  views_open(modal vacío)       │
   │◄────────────────────────►│                                │
   │                          │                                │
   │  [completa y submit] ───►│  robok_nueva_solicitud_view    │
   │                          │  parsea body del modal         │
   │                          │  crea Solicitud                │
   │                          │  set_routing(sol.id, channel) ►│
   │                          │  _run_workflow (thread)        │
   │                          │                                │
   │◄─ notificación resultado ───────────────────────────────►│
```

---

## Cambios en `main.py`

### Nueva función `_modal_nueva_solicitud(channel_id: str) -> dict`

Misma estructura que `_modal_editar_solicitud` pero sin `initial_value` en ningún campo. El `channel_id` se pasa en `private_metadata` para que el submit handler sepa dónde notificar al solicitante.

Campos del modal:
- **Tipo** — `static_select`: Aplicación / Tecnología
- **Nombre propuesto** — `plain_text_input`, hint: "sin espacios, ej: payments-gateway"
- **Propósito** — `plain_text_input`, multiline
- **Stack tecnológico** — `plain_text_input`, hint: "separados por coma, ej: python, fastapi, postgresql"
- **Dueño técnico** — `plain_text_input`
- **Área de negocio** — `plain_text_input`, opcional

### Handler `app_mention` (modificado)

Cuando el texto contiene "registrar", responde con un mensaje que incluye un botón Block Kit (`action_id: robok_abrir_nueva_solicitud`). El botón lleva el `channel_id` en su `value` para pasarlo al modal. Si el texto no contiene "registrar", responde con el mensaje de ayuda habitual.

### Nuevo action handler `robok_abrir_nueva_solicitud`

Recibe el click del botón, extrae el `channel_id` del `value`, y llama `client.views_open` con `_modal_nueva_solicitud(channel_id)`.

### Nuevo handler `/robok-registrar` (slash command)

```python
@slack_app.command("/robok-registrar")
def handle_registrar_command(ack, body, client):
    ack()
    client.views_open(
        trigger_id=body["trigger_id"],
        view=_modal_nueva_solicitud(channel_id=body["channel_id"]),
    )
```

### Nuevo view callback `robok_nueva_solicitud_view`

Extrae los campos del `body["view"]["state"]["values"]`, aplica la misma normalización que hoy hace `procesar_mensaje` (lowercase, replace espacios por guiones en nombre, split por coma en stack, strip `@` en dueño), crea una `Solicitud`, llama a `notifications.set_routing(sol.id, channel_id)` y lanza `_run_workflow` en un thread.

**Validación en submit** (usando `ack(response_action="errors", errors={...})`):
- Nombre no vacío
- Al menos un elemento en stack

### Simplificación de `handle_message`

Se elimina toda la lógica que procesaba el intake conversacional. Queda únicamente la rama de "retomar" en DM (listar borradores y abrir el modal de edición).

---

## Cambios en `SlackNotificationAdapter`

### Eliminaciones

- `CAMPOS_INTAKE` — lista de campos y preguntas del flujo conversacional
- `_conversations: dict` — estado del intake por usuario
- `iniciar_conversacion(user_id, channel)` — arrancaba la conversación
- `tiene_conversacion_activa(user_id)` — chequeaba si había conversación activa
- `procesar_mensaje(user_id, text)` — procesaba cada respuesta del usuario

### Adición

```python
def set_routing(self, solicitud_id: str, channel: str) -> None:
    self._routing[solicitud_id] = channel
```

El método `_routing` ya existe y se sigue usando igual para `notificar_solicitante`. Solo se expone como método público para que el submit handler pueda setearlo directamente, sin pasar por `iniciar_conversacion`.

### Sin cambios

Todo el flujo de aprobación, retomar, historial y notificaciones no se toca.

---

## Tests

### Eliminar

Tests del flujo conversacional en `test_intake.py` que prueben `procesar_mensaje` campo a campo — ya no existe esa lógica.

### Agregar

- Test del parsing del body del modal: dado un `body` con valores válidos, se crea una `Solicitud` con los campos correctos (nombre en lowercase, stack como lista, área None si vacía).
- Test de validación: body con nombre vacío devuelve error por campo; body con stack vacío devuelve error por campo.

Los tests de dominio (`test_workflow.py`, `test_validator.py`, etc.) no se modifican.

---

## Lo que no cambia

- Flujo de aprobación del arquitecto (botones, modales de modificar/rechazar)
- Flujo de retomar solicitud en borrador
- Historial (`/robok-historial`, botón "Ver detalle")
- `notificar_solicitante` y `_routing`
- Todos los modelos de dominio y el workflow

---

## Definition of done

- `@ROBOK registrar` en canal muestra botón → click abre el modal
- `/robok-registrar` en cualquier canal abre el modal directamente
- Submit del modal crea la solicitud y lanza el workflow correctamente
- Validaciones de nombre y stack muestran error en el modal sin cerrarlo
- Notificaciones al solicitante llegan al canal de origen (igual que hoy)
- El flujo conversacional está completamente eliminado del código
- Tests pasan (`uv run pytest tests/ -q`)
