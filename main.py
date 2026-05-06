from __future__ import annotations
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from robok.infra.llm_adapter import AnthropicLLMAdapter
from robok.infra.notification_adapter import SlackNotificationAdapter
from robok.infra.registration_adapter import StubRegistrationAdapter
from robok.infra.storage_adapter import SQLiteStorageAdapter

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)

CRITERIA_DIR = str(Path(__file__).parent / "robok" / "criteria")


def build_app() -> tuple[App, object]:
    slack_app = App(token=os.environ["SLACK_BOT_TOKEN"])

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
    registration = StubRegistrationAdapter()  # swap por adapter real cuando esté disponible

    # Handlers de Slack se registran aquí en US1/US2
    # @slack_app.message("registrar") → intake flow
    # @slack_app.action("aprobar") → approval flow

    logger.info("ROBOK inicializado — registration_url=%s", registration_url)
    return slack_app, storage


if __name__ == "__main__":
    slack_app, _ = build_app()
    handler = SocketModeHandler(slack_app, os.environ["SLACK_APP_TOKEN"])
    logger.info("⚡ ROBOK bot corriendo en Socket Mode")
    handler.start()
