from __future__ import annotations
import logging
import os
import threading
from pathlib import Path

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from robok.domain.models import Decision
from robok.domain.workflow import Workflow, SolicitudRechazada, SolicitudRequiereModificaciones
from robok.infra.llm_adapter import AnthropicLLMAdapter
from robok.infra.notification_adapter import SlackNotificationAdapter
from robok.infra.registration_adapter import StubRegistrationAdapter
from robok.infra.storage_adapter import SQLiteStorageAdapter

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)

CRITERIA_DIR = str(Path(__file__).parent / "robok" / "criteria")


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
        notifications.notificar_solicitante(
            solicitud.id,
            f":pencil2: Tu solicitud requiere *modificaciones* antes de continuar.\n\nObservaciones: {e.observaciones}\n\nCuando estés listo, mencioname con `@ROBOK registrar` para enviar una nueva solicitud.",
        )
    except Exception:
        logger.exception("Error inesperado en workflow — solicitud_id=%s", solicitud.id)
        notifications.notificar_solicitante(
            solicitud.id,
            ":warning: Ocurrió un error procesando tu solicitud. Por favor reintentá más tarde con `@ROBOK registrar`.",
        )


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
            if notifications.tiene_conversacion_activa(user_id):
                say(
                    text=":information_source: Ya tenés una solicitud activa. Respondé para continuar.",
                    channel=channel,
                )
                return
            _, pregunta = notifications.iniciar_conversacion(user_id, channel)
            say(
                text=f"¡Hola! Vamos a registrar un nuevo componente.\n\n{pregunta}",
                channel=channel,
            )
        else:
            say(
                text="Hola :wave: Mencioname con *registrar* para iniciar el registro de una aplicación o tecnología.",
                channel=channel,
            )

    # ── Intake: mensajes directos o en canal durante conversación activa ──
    @slack_app.message()
    def handle_message(message, say):
        user_id = message.get("user")
        channel = message.get("channel")
        text = message.get("text", "")

        # Ignorar mensajes de bots y mensajes sin usuario
        if not user_id or message.get("bot_id"):
            return

        # Slack dispara app_mention Y message para el mismo @bot mensaje.
        # El mention ya fue procesado por handle_mention — lo ignoramos aquí.
        if f"<@{_bot_user_id}>" in text:
            return

        if not notifications.tiene_conversacion_activa(user_id):
            return

        respuesta, solicitud_completa = notifications.procesar_mensaje(user_id, text)
        say(text=respuesta, channel=channel)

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

    logger.info("ROBOK inicializado — registration_url=%s", registration_url)
    return slack_app, storage, notifications, workflow


if __name__ == "__main__":
    slack_app, *_ = build_app()
    handler = SocketModeHandler(slack_app, os.environ["SLACK_APP_TOKEN"])
    logger.info("⚡ ROBOK bot corriendo en Socket Mode")
    handler.start()
