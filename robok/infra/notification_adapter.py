from __future__ import annotations
import logging
import threading
import unicodedata
from typing import Optional

from robok.domain.models import Decision, Propuesta
from robok.domain.ports import NotificationPort

logger = logging.getLogger(__name__)


class SlackNotificationAdapter(NotificationPort):
    def __init__(self, slack_app, approval_channel: str):
        self._app = slack_app
        self._approval_channel = approval_channel
        # aprobación: propuesta_id → {event: Event, decision: Decision | None}
        self._pending: dict[str, dict] = {}
        # routing: solicitud_id → channel (para notificar al solicitante)
        self._routing: dict[str, str] = {}
        # retomar: solicitud_id → {campos_editados: dict}
        self._retomar_pending: dict[str, dict] = {}

    # ── NotificationPort ──────────────────────────────────────────────────

    def enviar_propuesta_a_arquitecto(self, propuesta: Propuesta) -> None:
        val_lines = []
        for v in propuesta.validaciones:
            icon = "✅" if v.paso else "⚠️"
            line = f"{icon} *{v.tipo}*: {v.detalle}"
            if v.ids_similares:
                line += f"\n    › similares: `{'`, `'.join(v.ids_similares)}`"
            val_lines.append(line)
        val_text = "\n".join(val_lines)

        alerta_header = (
            ":rotating_light: *Esta propuesta tiene alertas — revisalas antes de decidir.*\n\n"
            if propuesta.tiene_alertas else ""
        )

        blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": "🏗️ Nueva solicitud de registro arquitectónico"},
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Nombre normalizado:*\n`{propuesta.nombre_normalizado}`"},
                    {"type": "mrkdwn", "text": f"*ID propuesta:*\n`{propuesta.id[:8]}...`"},
                ],
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Validaciones:*\n{val_text}"},
            },
        ]

        if propuesta.tiene_alertas:
            alertas_con_detalle = []
            for v in propuesta.validaciones:
                if not v.paso:
                    linea = f"⚠️ *{v.tipo.upper()}*: {v.detalle}"
                    if v.ids_similares:
                        linea += f"\n    › Registros similares: `{'`, `'.join(v.ids_similares)}`"
                    alertas_con_detalle.append(linea)
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": ":rotating_light: *Requiere atención antes de decidir:*\n" + "\n".join(alertas_con_detalle),
                },
            })

        blocks += [
            {"type": "divider"},
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "action_id": "robok_aprobar",
                        "text": {"type": "plain_text", "text": "✅ Aprobar"},
                        "style": "primary",
                        "value": propuesta.id,
                    },
                    {
                        "type": "button",
                        "action_id": "robok_modificar_modal",
                        "text": {"type": "plain_text", "text": "✏️ Pedir modificaciones"},
                        "value": propuesta.id,
                    },
                    {
                        "type": "button",
                        "action_id": "robok_rechazar_modal",
                        "text": {"type": "plain_text", "text": "❌ Rechazar"},
                        "style": "danger",
                        "value": propuesta.id,
                    },
                ],
            },
        ]

        self._app.client.chat_postMessage(
            channel=self._approval_channel,
            text=f"Nueva solicitud: {propuesta.nombre_normalizado}",
            blocks=blocks,
        )
        logger.info("Propuesta enviada al canal de aprobación — propuesta_id=%s", propuesta.id)

    def solicitar_decision(self, propuesta: Propuesta) -> Decision:
        event = threading.Event()
        self._pending[propuesta.id] = {"event": event, "decision": None}
        logger.info("Esperando decisión del arquitecto — propuesta_id=%s", propuesta.id)
        event.wait()
        result = self._pending.pop(propuesta.id)
        return result["decision"]

    def set_decision(self, propuesta_id: str, decision: Decision) -> None:
        if propuesta_id in self._pending:
            self._pending[propuesta_id]["decision"] = decision
            self._pending[propuesta_id]["event"].set()
            logger.info("Decisión registrada — propuesta_id=%s accion=%s", propuesta_id, decision.accion)
        else:
            logger.warning("set_decision: propuesta_id no encontrado — %s", propuesta_id)

    # ── Historial ─────────────────────────────────────────────────────────

    def formatear_listado_solicitudes(self, solicitudes) -> list[dict]:
        """Genera bloques Block Kit para el listado del historial."""
        if not solicitudes:
            return [{"type": "section", "text": {"type": "mrkdwn", "text": "_No hay solicitudes registradas._"}}]

        ICONOS = {
            "borrador": "📝",
            "en_validacion": "🔍",
            "pendiente_aprobacion": "⏳",
            "ejecutando": "⚙️",
            "completada": "✅",
            "rechazada": "❌",
        }
        blocks = [{"type": "header", "text": {"type": "plain_text", "text": "📋 Historial de solicitudes"}}]
        for sol in solicitudes:
            icono = ICONOS.get(sol.estado.value, "•")
            fecha = sol.creada_en.strftime("%Y-%m-%d %H:%M")
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{icono} *{sol.nombre_propuesto or sol.id[:8]}*  `{sol.estado.value}`\n_Solicitante: {sol.solicitante} — {fecha}_",
                },
                "accessory": {
                    "type": "button",
                    "action_id": "robok_ver_detalle",
                    "text": {"type": "plain_text", "text": "Ver detalle"},
                    "value": sol.id,
                },
            })
        return blocks

    def formatear_detalle_historial(self, solicitud, eventos) -> str:
        """Genera texto plano del detalle de una solicitud para mensaje efímero."""
        ICONOS_ROL = {"intake": "🔵", "validador": "🟡", "aprobador": "🟠", "ejecutor": "🟢", "sistema": "⚪"}

        lineas = [
            f"*Solicitud: {solicitud.nombre_propuesto or solicitud.id[:8]}*",
            f"Estado actual: `{solicitud.estado.value}`",
            f"Solicitante: {solicitud.solicitante}  |  Área: {solicitud.area_negocio or '—'}",
        ]
        if solicitud.id_registrado:
            lineas.append(f"ID registrado: `{solicitud.id_registrado}`")
        lineas += ["", "*Historial de eventos:*"]

        for ev in eventos:
            icono = ICONOS_ROL.get(ev.rol, "•")
            ts = ev.timestamp.strftime("%H:%M:%S")
            linea = f"{icono} `[{ev.rol}]` *{ev.accion}* — {ts}"
            if ev.accion == "registro_completado" and ev.payload.get("id_registrado"):
                linea += f"  →  `{ev.payload['id_registrado']}`"
            lineas.append(linea)

        if not eventos:
            lineas.append("_Sin eventos registrados._")
        return "\n".join(lineas)

    def set_routing(self, solicitud_id: str, channel: str) -> None:
        self._routing[solicitud_id] = channel

    def notificar_solicitante(self, solicitud_id: str, mensaje: str) -> None:
        channel = self._routing.get(solicitud_id)
        if channel:
            self._app.client.chat_postMessage(channel=channel, text=mensaje)
        else:
            logger.warning("No se encontró canal para solicitud_id=%s", solicitud_id)

    def solicitar_edicion(self, solicitud, feedback_previo: str) -> dict:
        # Los campos ya fueron pre-cargados por el modal submit handler antes de
        # lanzar el thread de retomar_solicitud.
        pending = self._retomar_pending.pop(solicitud.id, None)
        if pending is not None:
            return pending.get("campos_editados", {})
        logger.warning("solicitar_edicion: sin campos pre-cargados para solicitud_id=%s", solicitud.id)
        return {}

    def set_edicion(self, solicitud_id: str, campos_editados: dict) -> None:
        self._retomar_pending[solicitud_id] = {"campos_editados": campos_editados}
        logger.info("Edición pre-cargada — solicitud_id=%s campos=%s", solicitud_id, list(campos_editados.keys()))

    def notificar_requiere_modificaciones(self, solicitud, observaciones: str) -> None:
        channel = self._routing.get(solicitud.id)
        if not channel:
            logger.warning("notificar_requiere_modificaciones: sin canal para solicitud_id=%s", solicitud.id)
            return
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f":pencil2: *Tu solicitud `{solicitud.nombre_propuesto}` fue devuelta para modificaciones.*\n\n"
                        f"*Observaciones del arquitecto:*\n{observaciones}"
                    ),
                },
            },
            {"type": "divider"},
            {
                "type": "actions",
                "elements": [{
                    "type": "button",
                    "action_id": "robok_retomar_modal",
                    "text": {"type": "plain_text", "text": "✏️ Editar y reenviar"},
                    "style": "primary",
                    "value": solicitud.id,
                }],
            },
        ]
        self._app.client.chat_postMessage(
            channel=channel,
            text=f"Tu solicitud requiere modificaciones: {observaciones}",
            blocks=blocks,
        )
        logger.info("Notificación de modificaciones enviada — solicitud_id=%s", solicitud.id)
