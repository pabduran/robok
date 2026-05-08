# Modal Intake Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reemplazar el flujo conversacional de intake campo a campo por un modal de Slack que muestra todos los campos de una vez.

**Architecture:** `app_mention` con "registrar" responde con un botón (porque los eventos de mención no tienen `trigger_id`); el click del botón abre el modal. El slash command `/robok-registrar` lo abre directamente. El submit del modal parsea los campos, crea la `Solicitud` y lanza el workflow. Se elimina todo el código conversacional del `SlackNotificationAdapter`.

**Tech Stack:** Python, Slack Bolt (Socket Mode), SQLAlchemy, pytest

---

## Archivos afectados

| Archivo | Acción |
|---|---|
| `main.py` | Agregar `_parsear_campos_modal`, `_validar_campos_modal`, `_modal_nueva_solicitud`; actualizar `handle_mention`; agregar handlers `robok_abrir_nueva_solicitud`, `/robok-registrar`, `robok_nueva_solicitud_view`; simplificar `handle_message` |
| `robok/infra/notification_adapter.py` | Eliminar `CAMPOS_INTAKE`, `_conversations`, `iniciar_conversacion`, `tiene_conversacion_activa`, `procesar_mensaje`; agregar `set_routing` |
| `tests/infra/__init__.py` | Crear (vacío) |
| `tests/infra/test_modal_intake.py` | Crear — tests de parseo y validación del body del modal |

> `tests/domain/test_intake.py` NO se toca — prueba el dominio `IntakeRole`, no el adapter de Slack.

---

### Task 1: Tests del parseo del body del modal

**Files:**
- Create: `tests/infra/__init__.py`
- Create: `tests/infra/test_modal_intake.py`

- [ ] **Step 1: Crear `tests/infra/__init__.py`**

```bash
touch /home/pabduran/project/robok/tests/infra/__init__.py
```

- [ ] **Step 2: Escribir los tests**

Crear `tests/infra/test_modal_intake.py`:

```python
from main import _parsear_campos_modal, _validar_campos_modal


def _make_values(
    tipo="aplicacion",
    nombre="payments-gateway",
    proposito="Procesa pagos de clientes",
    stack="python, fastapi",
    dueno="jdoe",
    area="",
):
    return {
        "tipo_block": {"tipo_input": {"selected_option": {"value": tipo}}},
        "nombre_block": {"nombre_input": {"value": nombre}},
        "proposito_block": {"proposito_input": {"value": proposito}},
        "stack_block": {"stack_input": {"value": stack}},
        "dueno_block": {"dueno_input": {"value": dueno}},
        "area_block": {"area_input": {"value": area}},
    }


def test_parsear_normaliza_nombre():
    campos = _parsear_campos_modal(_make_values(nombre="Payments Gateway"))
    assert campos["nombre_propuesto"] == "payments-gateway"


def test_parsear_normaliza_stack():
    campos = _parsear_campos_modal(_make_values(stack="Python, FastAPI,  PostgreSQL"))
    assert campos["stack_declarado"] == ["python", "fastapi", "postgresql"]


def test_parsear_strip_arroba_dueno():
    campos = _parsear_campos_modal(_make_values(dueno="@jdoe"))
    assert campos["dueno_tecnico"] == "jdoe"


def test_parsear_area_vacia_es_none():
    for valor in ("", "ninguna", "no", "none", "-"):
        campos = _parsear_campos_modal(_make_values(area=valor))
        assert campos["area_negocio"] is None, f"falló con: {valor!r}"


def test_parsear_area_con_valor():
    campos = _parsear_campos_modal(_make_values(area="Pagos"))
    assert campos["area_negocio"] == "Pagos"


def test_validar_sin_errores():
    errores = _validar_campos_modal({
        "nombre_propuesto": "payments-gateway",
        "stack_declarado": ["python"],
    })
    assert errores == {}


def test_validar_nombre_vacio():
    errores = _validar_campos_modal({"nombre_propuesto": "", "stack_declarado": ["python"]})
    assert "nombre_block" in errores


def test_validar_stack_vacio():
    errores = _validar_campos_modal({"nombre_propuesto": "payments-gateway", "stack_declarado": []})
    assert "stack_block" in errores
```

- [ ] **Step 3: Correr los tests — deben fallar**

```bash
cd /home/pabduran/project/robok && uv run pytest tests/infra/test_modal_intake.py -v
```

Expected: `ImportError` — `_parsear_campos_modal` no existe aún.

---

### Task 2: Implementar `_parsear_campos_modal` y `_validar_campos_modal` en `main.py`

**Files:**
- Modify: `main.py`

- [ ] **Step 1: Agregar las dos funciones en `main.py`**

Insertar antes de la función `_modal_editar_solicitud`:

```python
def _parsear_campos_modal(values: dict) -> dict:
    tipo = values["tipo_block"]["tipo_input"]["selected_option"]["value"]
    nombre = values["nombre_block"]["nombre_input"]["value"].strip().lower().replace(" ", "-")
    proposito = values["proposito_block"]["proposito_input"]["value"].strip()
    stack = [s.strip().lower() for s in values["stack_block"]["stack_input"]["value"].split(",") if s.strip()]
    dueno = values["dueno_block"]["dueno_input"]["value"].strip().lstrip("@")
    area_raw = (values["area_block"]["area_input"].get("value") or "").strip()
    area = None if area_raw.lower() in ("", "ninguna", "no", "none", "-") else area_raw
    return {
        "tipo": tipo,
        "nombre_propuesto": nombre,
        "proposito": proposito,
        "stack_declarado": stack,
        "dueno_tecnico": dueno,
        "area_negocio": area,
    }


def _validar_campos_modal(campos: dict) -> dict:
    errores = {}
    if not campos.get("nombre_propuesto"):
        errores["nombre_block"] = "El nombre no puede estar vacío."
    if not campos.get("stack_declarado"):
        errores["stack_block"] = "Ingresá al menos una tecnología."
    return errores
```

- [ ] **Step 2: Correr tests — deben pasar**

```bash
cd /home/pabduran/project/robok && uv run pytest tests/infra/test_modal_intake.py -v
```

Expected: 9 tests PASS.

- [ ] **Step 3: Correr todos los tests**

```bash
cd /home/pabduran/project/robok && uv run pytest tests/ -q
```

Expected: todos PASS.

- [ ] **Step 4: Commit**

```bash
cd /home/pabduran/project/robok && git add tests/infra/__init__.py tests/infra/test_modal_intake.py main.py
git commit -m "$(cat <<'EOF'
feat: add _parsear_campos_modal and _validar_campos_modal

Funciones puras extraídas para el parseo y validación del body del modal de intake.

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
```

---

### Task 3: Limpiar `SlackNotificationAdapter` — eliminar flujo conversacional

**Files:**
- Modify: `robok/infra/notification_adapter.py`

- [ ] **Step 1: Eliminar `CAMPOS_INTAKE`**

Eliminar las siguientes líneas al inicio del archivo (antes de la clase):

```python
CAMPOS_INTAKE = [
    ("tipo",             "¿Qué querés registrar? Ingresá *aplicacion* o *tecnologia*."),
    ("nombre_propuesto", "¿Cómo se llamaría? (nombre corto, sin espacios, ej: `payments-gateway`)"),
    ("proposito",        "¿Para qué sirve? Describilo en una o dos oraciones."),
    ("stack_declarado",  "¿Qué tecnologías principales usará? (separadas por coma, ej: `python, fastapi, postgresql`)"),
    ("dueno_tecnico",    "¿Quién es el dueño técnico? (nombre o usuario, sin @)"),
    ("area_negocio",     "¿A qué área de negocio pertenece? (opcional — respondé `ninguna` para omitir)"),
]
```

- [ ] **Step 2: Eliminar `_conversations` del `__init__`**

En `__init__`, eliminar la línea:
```python
self._conversations: dict[str, dict] = {}
```

- [ ] **Step 3: Eliminar los tres métodos del flujo conversacional**

Eliminar completamente los métodos:
- `iniciar_conversacion(self, user_id, channel)`
- `tiene_conversacion_activa(self, user_id)`
- `procesar_mensaje(self, user_id, text)`

(Son los métodos bajo el comentario `# ── Intake conversacional ─────────────────────────────────────────────`)

- [ ] **Step 4: Agregar `set_routing`**

Dentro de la clase, junto a `notificar_solicitante`, agregar:

```python
def set_routing(self, solicitud_id: str, channel: str) -> None:
    self._routing[solicitud_id] = channel
```

- [ ] **Step 5: Correr todos los tests**

```bash
cd /home/pabduran/project/robok && uv run pytest tests/ -q
```

Expected: todos PASS.

- [ ] **Step 6: Commit**

```bash
cd /home/pabduran/project/robok && git add robok/infra/notification_adapter.py
git commit -m "$(cat <<'EOF'
refactor: eliminar flujo conversacional de SlackNotificationAdapter

Elimina CAMPOS_INTAKE, _conversations, iniciar_conversacion,
tiene_conversacion_activa y procesar_mensaje. Agrega set_routing.

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
```

---

### Task 4: Agregar `_modal_nueva_solicitud` y actualizar `handle_mention`

**Files:**
- Modify: `main.py`

- [ ] **Step 1: Agregar `_modal_nueva_solicitud` en `main.py`**

Insertar antes de `_modal_editar_solicitud`:

```python
def _modal_nueva_solicitud(channel_id: str) -> dict:
    return {
        "type": "modal",
        "callback_id": "robok_nueva_solicitud_view",
        "private_metadata": channel_id,
        "title": {"type": "plain_text", "text": "Nueva solicitud"},
        "submit": {"type": "plain_text", "text": "Enviar"},
        "close": {"type": "plain_text", "text": "Cancelar"},
        "blocks": [
            {
                "type": "input",
                "block_id": "tipo_block",
                "label": {"type": "plain_text", "text": "Tipo"},
                "element": {
                    "type": "static_select",
                    "action_id": "tipo_input",
                    "placeholder": {"type": "plain_text", "text": "Seleccioná uno..."},
                    "options": [
                        {"text": {"type": "plain_text", "text": "Aplicación"}, "value": "aplicacion"},
                        {"text": {"type": "plain_text", "text": "Tecnología"}, "value": "tecnologia"},
                    ],
                },
            },
            {
                "type": "input",
                "block_id": "nombre_block",
                "label": {"type": "plain_text", "text": "Nombre propuesto"},
                "hint": {"type": "plain_text", "text": "sin espacios, ej: payments-gateway"},
                "element": {
                    "type": "plain_text_input",
                    "action_id": "nombre_input",
                    "placeholder": {"type": "plain_text", "text": "payments-gateway"},
                },
            },
            {
                "type": "input",
                "block_id": "proposito_block",
                "label": {"type": "plain_text", "text": "Propósito"},
                "element": {
                    "type": "plain_text_input",
                    "action_id": "proposito_input",
                    "multiline": True,
                    "placeholder": {"type": "plain_text", "text": "Describí para qué sirve en una o dos oraciones."},
                },
            },
            {
                "type": "input",
                "block_id": "stack_block",
                "label": {"type": "plain_text", "text": "Stack tecnológico"},
                "hint": {"type": "plain_text", "text": "separados por coma, ej: python, fastapi, postgresql"},
                "element": {
                    "type": "plain_text_input",
                    "action_id": "stack_input",
                    "placeholder": {"type": "plain_text", "text": "python, fastapi, postgresql"},
                },
            },
            {
                "type": "input",
                "block_id": "dueno_block",
                "label": {"type": "plain_text", "text": "Dueño técnico"},
                "element": {
                    "type": "plain_text_input",
                    "action_id": "dueno_input",
                    "placeholder": {"type": "plain_text", "text": "nombre o usuario (sin @)"},
                },
            },
            {
                "type": "input",
                "block_id": "area_block",
                "label": {"type": "plain_text", "text": "Área de negocio"},
                "optional": True,
                "hint": {"type": "plain_text", "text": "opcional — dejá vacío para omitir"},
                "element": {
                    "type": "plain_text_input",
                    "action_id": "area_input",
                    "placeholder": {"type": "plain_text", "text": "Pagos, Identidad, Plataforma..."},
                },
            },
        ],
    }
```

- [ ] **Step 2: Actualizar `handle_mention` dentro de `build_app()`**

Reemplazar el bloque `if "registrar" in text:` del handler `handle_mention` por:

```python
if "registrar" in text:
    say(
        text="¡Hola! Completá el formulario para registrar una nueva aplicación o tecnología.",
        blocks=[
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "¡Hola! :wave: Completá el formulario para registrar una nueva aplicación o tecnología.",
                },
                "accessory": {
                    "type": "button",
                    "action_id": "robok_abrir_nueva_solicitud",
                    "text": {"type": "plain_text", "text": "📝 Iniciar registro"},
                    "style": "primary",
                    "value": channel,
                },
            }
        ],
    )
```

- [ ] **Step 3: Correr todos los tests**

```bash
cd /home/pabduran/project/robok && uv run pytest tests/ -q
```

Expected: todos PASS.

- [ ] **Step 4: Commit**

```bash
cd /home/pabduran/project/robok && git add main.py
git commit -m "$(cat <<'EOF'
feat: add _modal_nueva_solicitud and update handle_mention with button trigger

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
```

---

### Task 5: Action handler y slash command

**Files:**
- Modify: `main.py` (dentro de `build_app()`)

- [ ] **Step 1: Agregar action handler `robok_abrir_nueva_solicitud`**

Dentro de `build_app()`, después del handler `handle_mention`:

```python
@slack_app.action("robok_abrir_nueva_solicitud")
def handle_abrir_nueva_solicitud(ack, body, client):
    ack()
    channel_id = body["actions"][0]["value"]
    client.views_open(
        trigger_id=body["trigger_id"],
        view=_modal_nueva_solicitud(channel_id),
    )
```

- [ ] **Step 2: Agregar slash command `/robok-registrar`**

Dentro de `build_app()`, después del handler anterior:

```python
@slack_app.command("/robok-registrar")
def handle_registrar_command(ack, body, client):
    ack()
    client.views_open(
        trigger_id=body["trigger_id"],
        view=_modal_nueva_solicitud(channel_id=body["channel_id"]),
    )
```

- [ ] **Step 3: Correr todos los tests**

```bash
cd /home/pabduran/project/robok && uv run pytest tests/ -q
```

Expected: todos PASS.

- [ ] **Step 4: Commit**

```bash
cd /home/pabduran/project/robok && git add main.py
git commit -m "$(cat <<'EOF'
feat: add robok_abrir_nueva_solicitud action and /robok-registrar slash command

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
```

---

### Task 6: View callback `robok_nueva_solicitud_view`

**Files:**
- Modify: `main.py`

- [ ] **Step 1: Agregar `Solicitud` a los imports del top del archivo**

En `main.py`, la línea:
```python
from robok.domain.models import Decision
```
cambiarla por:
```python
from robok.domain.models import Decision, Solicitud
```

- [ ] **Step 2: Agregar el view callback dentro de `build_app()`**

Después del slash command handler del paso anterior:

```python
@slack_app.view("robok_nueva_solicitud_view")
def handle_nueva_solicitud_view(ack, body):
    values = body["view"]["state"]["values"]
    channel_id = body["view"]["private_metadata"]
    user_id = body["user"]["id"]

    campos = _parsear_campos_modal(values)
    errores = _validar_campos_modal(campos)
    if errores:
        ack(response_action="errors", errors=errores)
        return
    ack()

    sol = Solicitud(
        solicitante=user_id,
        canal_origen=f"slack:{channel_id}",
        tipo=campos["tipo"],
        nombre_propuesto=campos["nombre_propuesto"],
        proposito=campos["proposito"],
        stack_declarado=campos["stack_declarado"],
        dueno_tecnico=campos["dueno_tecnico"],
        area_negocio=campos["area_negocio"],
    )
    notifications.set_routing(sol.id, channel_id)

    threading.Thread(
        target=_run_workflow,
        args=(sol, workflow, notifications),
        daemon=True,
    ).start()
```

- [ ] **Step 3: Correr todos los tests**

```bash
cd /home/pabduran/project/robok && uv run pytest tests/ -q
```

Expected: todos PASS.

- [ ] **Step 4: Commit**

```bash
cd /home/pabduran/project/robok && git add main.py
git commit -m "$(cat <<'EOF'
feat: add robok_nueva_solicitud_view submit handler

Parsea el body del modal, valida campos, crea Solicitud y lanza workflow.

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
```

---

### Task 7: Simplificar `handle_message`

**Files:**
- Modify: `main.py` (dentro de `build_app()`)

- [ ] **Step 1: Reemplazar el handler `handle_message` completo**

Reemplazar todo el handler `handle_message` actual por:

```python
@slack_app.message()
def handle_message(message, say):
    user_id = message.get("user")
    channel = message.get("channel")
    text = message.get("text", "")
    channel_type = message.get("channel_type", "")

    if not user_id or message.get("bot_id"):
        return

    is_dm = channel_type == "im"
    mentions_bot = f"<@{_bot_user_id}>" in text

    # En canales, app_mention ya manejó la mención — ignorar acá
    if not is_dm and mentions_bot:
        return

    if not is_dm:
        return

    # En DMs con mención: derivar al slash command (no hay trigger_id para abrir modal)
    if mentions_bot:
        say(text="Usá `/robok-registrar` para iniciar un nuevo registro, o escribí *retomar* para editar uno en borrador.")
        return

    # DMs sin mención: retomar borrador
    if "retomar" in text.lower():
        borradores = storage.listar_borradores_de_solicitante(user_id)
        if not borradores:
            say(text=":memo: No tenés solicitudes en borrador para retomar.")
        else:
            blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "*Tus solicitudes en borrador:*"}}]
            for sol in borradores:
                fecha = sol.creada_en.strftime("%Y-%m-%d")
                blocks.append({
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f"*{sol.nombre_propuesto or sol.id[:8]}*\n_{fecha}_"},
                    "accessory": {
                        "type": "button",
                        "action_id": "robok_retomar_modal",
                        "text": {"type": "plain_text", "text": "✏️ Editar"},
                        "value": sol.id,
                    },
                })
            say(blocks=blocks, text="Tus solicitudes en borrador")
    else:
        say(text="Hola :wave: Usá `/robok-registrar` para iniciar un nuevo registro, o escribí *retomar* para editar uno en borrador.")
```

- [ ] **Step 2: Correr todos los tests**

```bash
cd /home/pabduran/project/robok && uv run pytest tests/ -q
```

Expected: todos PASS.

- [ ] **Step 3: Commit**

```bash
cd /home/pabduran/project/robok && git add main.py
git commit -m "$(cat <<'EOF'
refactor: simplify handle_message — remove conversational intake logic

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
```

---

### Task 8: Registrar el slash command en Slack App Dashboard (manual)

> Este paso es manual — no requiere cambios de código.

- [ ] **Step 1: Ir al panel de la app**

Abrir https://api.slack.com/apps → seleccionar la app ROBOK.

- [ ] **Step 2: Agregar el slash command**

En "Slash Commands" → "Create New Command":
- **Command:** `/robok-registrar`
- **Request URL:** (en Socket Mode no aplica — dejarlo vacío o con cualquier URL placeholder)
- **Short Description:** `Iniciar registro de aplicación o tecnología`

- [ ] **Step 3: Reinstalar la app**

En "Install App" → "Reinstall to Workspace" para que el comando quede disponible en el workspace.

---

### Task 9: Smoke test end-to-end

- [ ] **Step 1: Levantar el bot**

```bash
cd /home/pabduran/project/robok && uv run python main.py >> /tmp/robok-bot.log 2>&1 &
tail -f /tmp/robok-bot.log | grep -v "Sending\|Received"
```

- [ ] **Step 2: Probar mención en canal**

En Slack: `@ROBOK registrar` → debe aparecer el botón "📝 Iniciar registro" → click → debe abrirse el modal con todos los campos.

- [ ] **Step 3: Probar slash command**

En Slack: `/robok-registrar` → debe abrirse el modal directamente, sin mensajes previos.

- [ ] **Step 4: Probar validación en el modal**

Dejar el campo "Nombre propuesto" vacío → submit → el modal NO se cierra y muestra el error "El nombre no puede estar vacío." debajo del campo.

- [ ] **Step 5: Probar flujo completo**

Completar todos los campos en el modal → submit → el workflow debe ejecutarse: validación arquitectónica y propuesta en el canal de aprobación.

- [ ] **Step 6: Verificar eliminación del flujo conversacional**

Enviar un mensaje directo al bot (sin usar el modal). El bot debe responder con ayuda sobre `/robok-registrar`, no iniciar una conversación campo a campo.

- [ ] **Step 7: Kill bot al terminar**

```bash
kill $(pgrep -f "python main.py")
```
