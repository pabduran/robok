from __future__ import annotations
import logging
import os
import threading
from pathlib import Path

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from robok.domain.models import Decision, Solicitud
from robok.domain.workflow import Workflow, SolicitudRechazada, SolicitudRequiereModificaciones, SolicitudNoRetomable
from robok.infra.llm_adapter import AnthropicLLMAdapter
from robok.infra.notification_adapter import SlackNotificationAdapter
from robok.infra.registration_adapter import StubRegistrationAdapter
from robok.infra.storage_adapter import SQLiteStorageAdapter

load_dotenv()
logging.basicConfig(level=logging.DEBUG, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)

CRITERIA_DIR = str(Path(__file__).parent / "robok" / "criteria")


def _parsear_campos_modal(values: dict) -> dict:
    tipo = values["tipo_block"]["tipo_input"]["selected_option"]["value"]
    nombre = values["nombre_block"]["nombre_input"]["value"].strip().lower().replace(" ", "-")
    proposito = values["proposito_block"]["proposito_input"]["value"].strip()
    stack = [s.strip().lower() for s in values["stack_block"]["stack_input"]["value"].split(",") if s.strip()]
    dueno = values["dueno_block"]["dueno_input"]["value"].strip().removeprefix("@")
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


def _modal_editar_solicitud(solicitud) -> dict:
    tipo_label = "Aplicación" if solicitud.tipo == "aplicacion" else "Tecnología"
    tipo_option = {"text": {"type": "plain_text", "text": tipo_label}, "value": solicitud.tipo or "aplicacion"}
    return {
        "type": "modal",
        "callback_id": "robok_edicion_view",
        "private_metadata": solicitud.id,
        "title": {"type": "plain_text", "text": "Editar solicitud"},
        "submit": {"type": "plain_text", "text": "Reenviar"},
        "close": {"type": "plain_text", "text": "Cancelar"},
        "blocks": [
            {
                "type": "input",
                "block_id": "tipo_block",
                "label": {"type": "plain_text", "text": "Tipo"},
                "element": {
                    "type": "static_select",
                    "action_id": "tipo_input",
                    "initial_option": tipo_option,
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
                    "initial_value": solicitud.nombre_propuesto or "",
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
                    "initial_value": solicitud.proposito or "",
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
                    "initial_value": ", ".join(solicitud.stack_declarado) if solicitud.stack_declarado else "",
                },
            },
            {
                "type": "input",
                "block_id": "dueno_block",
                "label": {"type": "plain_text", "text": "Dueño técnico"},
                "element": {
                    "type": "plain_text_input",
                    "action_id": "dueno_input",
                    "initial_value": solicitud.dueno_tecnico or "",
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
                    "initial_value": solicitud.area_negocio or "",
                },
            },
        ],
    }


def _run_workflow(solicitud, workflow: Workflow, notifications: SlackNotificationAdapter) -> None:
    """Ejecuta el workflow en un thread separado para no bloquear el handler de Slack."""
    try:
        id_registro = workflow.procesar_solicitud(solicitud)
        logger.info("Registro completado — id=%s", id_registro)
    except SolicitudRechazada as e:
        notifications.notificar_solicitante(
            solicitud.id,
            f":x: Tu solicitud fue *rechazada*.\n\nMotivo: {e.motivo}",
        )
    except SolicitudRequiereModificaciones as e:
        notifications.notificar_requiere_modificaciones(solicitud, e.observaciones)
    except Exception:
        logger.exception("Error inesperado en workflow — solicitud_id=%s", solicitud.id)
        notifications.notificar_solicitante(
            solicitud.id,
            ":warning: Ocurrió un error procesando tu solicitud. Por favor reintentá más tarde con `@ROBOK registrar`.",
        )


def _run_retomar(solicitud_id: str, user_id: str, workflow: Workflow, notifications: SlackNotificationAdapter) -> None:
    """Ejecuta retomar_solicitud en un thread separado tras la edición en el modal."""
    try:
        id_registro = workflow.retomar_solicitud(solicitud_id, user_id)
        logger.info("Retomar completado — solicitud_id=%s id_registro=%s", solicitud_id, id_registro)
        notifications.notificar_solicitante(
            solicitud_id,
            f":white_check_mark: ¡Tu solicitud fue reenviada al arquitecto!",
        )
    except SolicitudNoRetomable as e:
        notifications.notificar_solicitante(solicitud_id, f":warning: No se puede retomar: {e.motivo}")
    except SolicitudRechazada as e:
        notifications.notificar_solicitante(solicitud_id, f":x: Tu solicitud fue *rechazada*.\n\nMotivo: {e.motivo}")
    except SolicitudRequiereModificaciones as e:
        try:
            from robok.infra.storage_adapter import SQLiteStorageAdapter as _SA
            # solicitud actualizada desde storage para tener los datos frescos
            notifications.notificar_requiere_modificaciones(
                workflow._storage.obtener_solicitud(solicitud_id), e.observaciones
            )
        except Exception:
            notifications.notificar_solicitante(solicitud_id, f":pencil2: El arquitecto pidió más cambios: {e.observaciones}")
    except Exception:
        logger.exception("Error en retomar_solicitud — solicitud_id=%s", solicitud_id)
        notifications.notificar_solicitante(solicitud_id, ":warning: Error procesando la solicitud. Intentá de nuevo.")


def build_app() -> tuple[App, SQLiteStorageAdapter, SlackNotificationAdapter, Workflow]:
    slack_app = App(token=os.environ["SLACK_BOT_TOKEN"])
    _bot_user_id = slack_app.client.auth_test()["user_id"]

    llm = AnthropicLLMAdapter(api_key=os.environ["ANTHROPIC_API_KEY"])
    storage = SQLiteStorageAdapter(
        database_url=os.environ.get("DATABASE_URL", "sqlite:///./robok.db"),
        criteria_dir=CRITERIA_DIR,
    )
    notifications = SlackNotificationAdapter(
        slack_app=slack_app,
        approval_channel=os.environ["SLACK_APPROVAL_CHANNEL"],
    )
    registration_url = os.environ.get("REGISTRATION_SYSTEM_URL", "stub")
    registration = StubRegistrationAdapter()

    workflow = Workflow(
        llm=llm,
        storage=storage,
        notifications=notifications,
        registration=registration,
    )

    # ── Eventos de canal (silenciar warnings de Bolt) ─────────────────────
    @slack_app.event({"type": "message", "subtype": "channel_name"})
    def handle_channel_rename(event, logger):
        logger.debug("Canal renombrado: %s", event.get("name"))

    # ── Intake: mencionar al bot con "registrar" ───────────────────────────
    @slack_app.event("app_mention")
    def handle_mention(event, say):
        text = event.get("text", "").lower()
        user_id = event["user"]
        channel = event["channel"]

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
                channel=channel,
            )
        else:
            say(
                text="Hola :wave: Mencioname con *registrar* para iniciar el registro de una aplicación o tecnología.",
                channel=channel,
            )

    # ── Intake: botón "Iniciar registro" (abre modal) ──────────────────────
    @slack_app.action("robok_abrir_nueva_solicitud")
    def handle_abrir_nueva_solicitud(ack, body, client):
        ack()
        channel_id = body["actions"][0]["value"]
        client.views_open(
            trigger_id=body["trigger_id"],
            view=_modal_nueva_solicitud(channel_id),
        )

    # ── Intake: slash command /robok-registrar ─────────────────────────────
    @slack_app.command("/robok-registrar")
    def handle_registrar_command(ack, body, client):
        ack()
        client.views_open(
            trigger_id=body["trigger_id"],
            view=_modal_nueva_solicitud(channel_id=body["channel_id"]),
        )

    # ── Intake: modal submit handler ───────────────────────────────────────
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

    # ── Intake: mensajes directos o en canal durante conversación activa ──
    @slack_app.message()
    def handle_message(message, say):
        user_id = message.get("user")
        channel = message.get("channel")
        text = message.get("text", "")
        subtype = message.get("subtype")
        channel_type = message.get("channel_type", "")

        logger.debug(
            "handle_message — user=%s channel=%s channel_type=%s subtype=%s bot_id=%s text=%r",
            user_id, channel, channel_type, subtype, message.get("bot_id"), text,
        )

        # Ignorar mensajes de bots y mensajes sin usuario
        if not user_id or message.get("bot_id"):
            logger.debug("handle_message — ignorado (sin user o es bot)")
            return

        is_dm = channel_type == "im"
        mentions_bot = f"<@{_bot_user_id}>" in text

        # En DMs, app_mention NO se dispara — las menciones llegan como message.im.
        # Las manejamos aquí con la misma lógica que handle_mention.
        if is_dm and mentions_bot:
            logger.debug("handle_message — DM con mención al bot, procesando como mention")
            if "registrar" in text.lower():
                if notifications.tiene_conversacion_activa(user_id):
                    say(text=":information_source: Ya tenés una solicitud activa. Respondé para continuar.")
                    return
                _, pregunta = notifications.iniciar_conversacion(user_id, channel)
                say(text=f"¡Hola! Vamos a registrar un nuevo componente.\n\n{pregunta}")
            else:
                say(text="Hola :wave: Escribí *registrar* para iniciar el registro de una aplicación o tecnología.")
            return

        # En canales, app_mention Y message se disparan para el mismo evento.
        # handle_mention ya lo procesó — lo ignoramos aquí.
        if not is_dm and mentions_bot:
            logger.debug("handle_message — ignorado (canal + mención al bot, ya manejado por handle_mention)")
            return

        tiene_conv = notifications.tiene_conversacion_activa(user_id)
        logger.debug("handle_message — tiene_conversacion_activa(%s)=%s", user_id, tiene_conv)

        if not tiene_conv:
            if is_dm and "registrar" in text.lower():
                logger.debug("handle_message — DM con 'registrar', iniciando conversación")
                _, pregunta = notifications.iniciar_conversacion(user_id, channel)
                say(text=f"¡Hola! Vamos a registrar un nuevo componente.\n\n{pregunta}")
            elif is_dm and "retomar" in text.lower():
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
            elif is_dm:
                say(text="Hola :wave: Escribí *registrar* para iniciar un nuevo registro, o *retomar* para editar uno en borrador.")
            return

        logger.debug("handle_message — procesando mensaje de %s: %r", user_id, text)
        try:
            respuesta, solicitud_completa = notifications.procesar_mensaje(user_id, text)
            logger.debug("handle_message — respuesta=%r solicitud_completa=%s", respuesta, solicitud_completa is not None)
            say(text=respuesta, channel=channel)
            logger.debug("handle_message — say() enviado a channel=%s", channel)
        except Exception:
            logger.exception("handle_message — error procesando mensaje de %s", user_id)
            return

        if solicitud_completa is not None:
            # Lanzar workflow en background para no bloquear el handler
            threading.Thread(
                target=_run_workflow,
                args=(solicitud_completa, workflow, notifications),
                daemon=True,
            ).start()

    # ── Historial: slash command ───────────────────────────────────────────
    @slack_app.command("/robok-historial")
    def handle_historial(ack, respond, command):
        ack()
        texto = command.get("text", "").strip()
        estado_filtro = texto if texto else None
        solicitudes = storage.listar_solicitudes(limite=10, estado_filtro=estado_filtro)
        blocks = notifications.formatear_listado_solicitudes(solicitudes)
        respond(blocks=blocks, text="Historial de solicitudes ROBOK", response_type="ephemeral")

    # ── Historial: botón Ver detalle ───────────────────────────────────────
    @slack_app.action("robok_ver_detalle")
    def handle_ver_detalle(ack, body, client):
        ack()
        solicitud_id = body["actions"][0]["value"]
        user_id = body["user"]["id"]
        channel_id = body["channel"]["id"]
        try:
            solicitud, eventos = storage.obtener_historial_completo(solicitud_id)
            texto = notifications.formatear_detalle_historial(solicitud, eventos)
        except KeyError:
            texto = f":warning: No se encontró la solicitud `{solicitud_id[:8]}`."
        client.chat_postEphemeral(channel=channel_id, user=user_id, text=texto)

    # ── Aprobación: botón Aprobar ──────────────────────────────────────────
    @slack_app.action("robok_aprobar")
    def handle_aprobar(ack, body, client):
        ack()
        propuesta_id = body["actions"][0]["value"]
        arquitecto_id = body["user"]["id"]
        decision = Decision(
            propuesta_id=propuesta_id,
            accion="aprobar",
            arquitecto_id=arquitecto_id,
        )
        notifications.set_decision(propuesta_id, decision)
        client.chat_update(
            channel=body["channel"]["id"],
            ts=body["message"]["ts"],
            text=f"✅ Aprobado por <@{arquitecto_id}>",
            blocks=[
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"✅ *Solicitud aprobada* por <@{arquitecto_id}>",
                    },
                }
            ],
        )

    # ── Aprobación: botón Pedir modificaciones → abre modal ───────────────
    @slack_app.action("robok_modificar_modal")
    def handle_modificar_modal(ack, body, client):
        ack()
        propuesta_id = body["actions"][0]["value"]
        client.views_open(
            trigger_id=body["trigger_id"],
            view={
                "type": "modal",
                "callback_id": "robok_modificar_view",
                "private_metadata": propuesta_id,
                "title": {"type": "plain_text", "text": "Pedir modificaciones"},
                "submit": {"type": "plain_text", "text": "Enviar"},
                "close": {"type": "plain_text", "text": "Cancelar"},
                "blocks": [
                    {
                        "type": "input",
                        "block_id": "observaciones_block",
                        "label": {"type": "plain_text", "text": "Observaciones para el solicitante"},
                        "element": {
                            "type": "plain_text_input",
                            "action_id": "observaciones_input",
                            "multiline": True,
                            "placeholder": {
                                "type": "plain_text",
                                "text": "Describí qué debe cambiar antes de aprobar...",
                            },
                        },
                    }
                ],
            },
        )

    # ── Aprobación: botón Rechazar → abre modal ───────────────────────────
    @slack_app.action("robok_rechazar_modal")
    def handle_rechazar_modal(ack, body, client):
        ack()
        propuesta_id = body["actions"][0]["value"]
        client.views_open(
            trigger_id=body["trigger_id"],
            view={
                "type": "modal",
                "callback_id": "robok_rechazar_view",
                "private_metadata": propuesta_id,
                "title": {"type": "plain_text", "text": "Rechazar solicitud"},
                "submit": {"type": "plain_text", "text": "Rechazar"},
                "close": {"type": "plain_text", "text": "Cancelar"},
                "blocks": [
                    {
                        "type": "input",
                        "block_id": "motivo_block",
                        "label": {"type": "plain_text", "text": "Motivo del rechazo"},
                        "element": {
                            "type": "plain_text_input",
                            "action_id": "motivo_input",
                            "multiline": True,
                            "placeholder": {
                                "type": "plain_text",
                                "text": "Explicá por qué se rechaza esta solicitud...",
                            },
                        },
                    }
                ],
            },
        )

    # ── Modal submit: modificaciones ──────────────────────────────────────
    @slack_app.view("robok_modificar_view")
    def handle_modificar_view(ack, body, client):
        ack()
        propuesta_id = body["view"]["private_metadata"]
        arquitecto_id = body["user"]["id"]
        observaciones = (
            body["view"]["state"]["values"]["observaciones_block"]["observaciones_input"]["value"]
        )
        decision = Decision(
            propuesta_id=propuesta_id,
            accion="modificar",
            arquitecto_id=arquitecto_id,
            observaciones=observaciones,
        )
        notifications.set_decision(propuesta_id, decision)
        client.chat_postMessage(
            channel=os.environ["SLACK_APPROVAL_CHANNEL"],
            text=f"✏️ <@{arquitecto_id}> solicitó modificaciones: {observaciones}",
        )

    # ── Modal submit: rechazo ─────────────────────────────────────────────
    @slack_app.view("robok_rechazar_view")
    def handle_rechazar_view(ack, body, client):
        ack()
        propuesta_id = body["view"]["private_metadata"]
        arquitecto_id = body["user"]["id"]
        motivo = (
            body["view"]["state"]["values"]["motivo_block"]["motivo_input"]["value"]
        )
        decision = Decision(
            propuesta_id=propuesta_id,
            accion="rechazar",
            arquitecto_id=arquitecto_id,
            observaciones=motivo,
        )
        notifications.set_decision(propuesta_id, decision)
        client.chat_postMessage(
            channel=os.environ["SLACK_APPROVAL_CHANNEL"],
            text=f"❌ <@{arquitecto_id}> rechazó la solicitud: {motivo}",
        )

    # ── Retomar: botón "Editar y reenviar" (desde DM de modificaciones o listing) ──
    @slack_app.action("robok_retomar_modal")
    def handle_retomar_modal(ack, body, client):
        ack()
        solicitud_id = body["actions"][0]["value"]
        try:
            solicitud = storage.obtener_solicitud(solicitud_id)
        except KeyError:
            logger.error("retomar_modal: solicitud no encontrada — %s", solicitud_id)
            return
        client.views_open(trigger_id=body["trigger_id"], view=_modal_editar_solicitud(solicitud))

    # ── Retomar: submit del modal de edición ──────────────────────────────
    @slack_app.view("robok_edicion_view")
    def handle_edicion_view(ack, body):
        ack()
        solicitud_id = body["view"]["private_metadata"]
        user_id = body["user"]["id"]
        values = body["view"]["state"]["values"]

        tipo = values["tipo_block"]["tipo_input"]["selected_option"]["value"]
        nombre = values["nombre_block"]["nombre_input"]["value"].strip().lower().replace(" ", "-")
        proposito = values["proposito_block"]["proposito_input"]["value"].strip()
        stack = [s.strip().lower() for s in values["stack_block"]["stack_input"]["value"].split(",") if s.strip()]
        dueno = values["dueno_block"]["dueno_input"]["value"].strip().removeprefix("@")
        area_raw = (values["area_block"]["area_input"].get("value") or "").strip()
        area = None if area_raw.lower() in ("", "ninguna", "no", "none", "-") else area_raw

        campos_editados = {
            "tipo": tipo,
            "nombre_propuesto": nombre,
            "proposito": proposito,
            "stack_declarado": stack,
            "dueno_tecnico": dueno,
            "area_negocio": area,
        }

        logger.debug("edicion_view — solicitud_id=%s campos=%s", solicitud_id, list(campos_editados.keys()))
        notifications.set_edicion(solicitud_id, campos_editados)
        threading.Thread(
            target=_run_retomar,
            args=(solicitud_id, user_id, workflow, notifications),
            daemon=True,
        ).start()

    logger.info("ROBOK inicializado — registration_url=%s", registration_url)
    return slack_app, storage, notifications, workflow


if __name__ == "__main__":
    slack_app, *_ = build_app()
    handler = SocketModeHandler(slack_app, os.environ["SLACK_APP_TOKEN"])
    logger.info("⚡ ROBOK bot corriendo en Socket Mode")
    handler.start()
