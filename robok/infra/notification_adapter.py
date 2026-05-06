from __future__ import annotations
import logging

from robok.domain.models import Propuesta
from robok.domain.ports import NotificationPort

logger = logging.getLogger(__name__)


class SlackNotificationAdapter(NotificationPort):
    """Adapter de notificaciones via Slack.

    Implementación completa en US1/US2. Por ahora expone la estructura
    y el wiring con slack_bolt se completa en main.py.
    """

    def __init__(self, slack_app, approval_channel: str):
        self._app = slack_app
        self._approval_channel = approval_channel

    def enviar_propuesta_a_arquitecto(self, propuesta: Propuesta) -> None:
        # Implementación completa en US2 (T022)
        logger.info(
            "PLACEHOLDER: enviar propuesta al arquitecto — propuesta_id=%s alertas=%d",
            propuesta.id,
            len(propuesta.alertas),
        )

    def notificar_solicitante(self, solicitud_id: str, mensaje: str) -> None:
        # Implementación completa en US2 (T025)
        logger.info(
            "PLACEHOLDER: notificar solicitante — solicitud_id=%s msg_len=%d",
            solicitud_id,
            len(mensaje),
        )
