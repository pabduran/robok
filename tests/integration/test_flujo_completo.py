"""
Test de integración end-to-end: US1 + US2 completo.

Usa SQLite en memoria y stubs para LLM/Slack/Registro.
No requiere credenciales reales — corre con `uv run pytest tests/integration/`.
"""
from __future__ import annotations
from pathlib import Path

import pytest

from robok.domain.models import Decision, EstadoSolicitud, Propuesta, Solicitud
from robok.domain.ports import NotificationPort
from robok.domain.workflow import Workflow, SolicitudRechazada, SolicitudRequiereModificaciones
from robok.infra.registration_adapter import StubRegistrationAdapter
from robok.infra.storage_adapter import SQLiteStorageAdapter
from tests.domain.conftest import LLMPortMock

CRITERIA_DIR = str(Path(__file__).parent.parent.parent / "robok" / "criteria")


class NotificationStub(NotificationPort):
    """Stub de Slack: captura propuestas y devuelve la decisión configurada."""

    def __init__(self, accion: str = "aprobar", observaciones: str = ""):
        self._accion = accion
        self._observaciones = observaciones
        self.propuestas_enviadas: list[Propuesta] = []
        self.notificaciones: list[dict] = []

    def enviar_propuesta_a_arquitecto(self, propuesta: Propuesta) -> None:
        self.propuestas_enviadas.append(propuesta)

    def solicitar_decision(self, propuesta: Propuesta) -> Decision:
        return Decision(
            propuesta_id=propuesta.id,
            accion=self._accion,
            arquitecto_id="arch-integration-test",
            observaciones=self._observaciones,
        )

    def notificar_solicitante(self, solicitud_id: str, mensaje: str) -> None:
        self.notificaciones.append({"solicitud_id": solicitud_id, "mensaje": mensaje})

    def solicitar_edicion(self, solicitud, feedback_previo: str) -> dict:
        return {}


@pytest.fixture
def storage():
    return SQLiteStorageAdapter(database_url="sqlite:///:memory:", criteria_dir=CRITERIA_DIR)


def _solicitud() -> Solicitud:
    return Solicitud(
        solicitante="integration-user",
        canal_origen="test:integration",
        tipo="aplicacion",
        nombre_propuesto="payments-gateway",
        proposito="Centraliza los pagos de todas las BUs",
        stack_declarado=["python", "fastapi", "postgresql"],
        dueno_tecnico="jsmith",
        area_negocio="finanzas",
    )


def _workflow(storage, accion: str = "aprobar", observaciones: str = "") -> tuple[Workflow, NotificationStub]:
    notifications = NotificationStub(accion=accion, observaciones=observaciones)
    wf = Workflow(
        llm=LLMPortMock(),
        storage=storage,
        notifications=notifications,
        registration=StubRegistrationAdapter(),
    )
    return wf, notifications


# ── US1: Flujo de registro exitoso ────────────────────────────────────────────

def test_happy_path_retorna_id_stub(storage):
    wf, _ = _workflow(storage)
    id_reg = wf.procesar_solicitud(_solicitud())
    assert id_reg.startswith("STUB-")


def test_happy_path_solicitud_en_completada(storage):
    wf, _ = _workflow(storage)
    sol = _solicitud()
    wf.procesar_solicitud(sol)
    assert sol.estado == EstadoSolicitud.COMPLETADA


def test_happy_path_solicitud_persistida(storage):
    wf, _ = _workflow(storage)
    sol = _solicitud()
    wf.procesar_solicitud(sol)
    recuperada = storage.obtener_solicitud(sol.id)
    assert recuperada.estado == EstadoSolicitud.COMPLETADA


def test_happy_path_propuesta_enviada_al_arquitecto(storage):
    wf, notifications = _workflow(storage)
    wf.procesar_solicitud(_solicitud())
    assert len(notifications.propuestas_enviadas) == 1
    assert notifications.propuestas_enviadas[0].nombre_normalizado.startswith("APP-")


# ── US2: Gate de aprobación ───────────────────────────────────────────────────

def test_rechazo_solicitud_queda_rechazada(storage):
    wf, _ = _workflow(storage, accion="rechazar", observaciones="Ya existe APP-payments-core")
    sol = _solicitud()
    with pytest.raises(SolicitudRechazada):
        wf.procesar_solicitud(sol)
    recuperada = storage.obtener_solicitud(sol.id)
    assert recuperada.estado == EstadoSolicitud.RECHAZADA


def test_modificar_solicitud_vuelve_a_borrador(storage):
    wf, _ = _workflow(storage, accion="modificar", observaciones="Cambiar el nombre")
    sol = _solicitud()
    with pytest.raises(SolicitudRequiereModificaciones):
        wf.procesar_solicitud(sol)
    recuperada = storage.obtener_solicitud(sol.id)
    assert recuperada.estado == EstadoSolicitud.BORRADOR


def test_notificacion_al_solicitante_al_completar(storage):
    wf, notifications = _workflow(storage)
    wf.procesar_solicitud(_solicitud())
    assert any("listo" in n["mensaje"].lower() for n in notifications.notificaciones)


# ── Trazabilidad completa ─────────────────────────────────────────────────────

def test_todos_los_roles_registran_eventos(storage):
    wf, _ = _workflow(storage)
    sol = _solicitud()
    wf.procesar_solicitud(sol)
    _, eventos = storage.obtener_historial_completo(sol.id)
    roles = {e.rol for e in eventos}
    assert "intake" in roles
    assert "validador" in roles
    assert "aprobador" in roles
    assert "ejecutor" in roles


def test_historial_completo_accesible_post_ejecucion(storage):
    wf, _ = _workflow(storage)
    sol = _solicitud()
    wf.procesar_solicitud(sol)
    solicitud_rec, eventos = storage.obtener_historial_completo(sol.id)
    assert solicitud_rec.nombre_propuesto == "payments-gateway"
    assert len(eventos) >= 4
