from __future__ import annotations
import pytest
from robok.domain.models import EstadoSolicitud, Solicitud
from robok.domain.workflow import Workflow, SolicitudNoRetomable
from tests.domain.conftest import (
    StoragePortMock,
    NotificationPortMock,
    RegistrationPortMock,
)


def _solicitud_borrador(solicitante: str = "pablo") -> Solicitud:
    return Solicitud(
        solicitante=solicitante,
        canal_origen="cli:local",
        tipo="aplicacion",
        nombre_propuesto="my-app",
        proposito="app de prueba",
        stack_declarado=["python"],
        dueno_tecnico="juan",
    )


@pytest.fixture
def storage():
    return StoragePortMock()


@pytest.fixture
def notifications():
    return NotificationPortMock()


@pytest.fixture
def registration():
    return RegistrationPortMock()


@pytest.fixture
def workflow(storage, notifications, registration):
    return Workflow(
        llm=None,
        storage=storage,
        notifications=notifications,
        registration=registration,
    )


class TestRetormarSolicitudFlujoCompleto:
    def test_retomar_borrador_reinicia_flujo_y_retorna_id(self, workflow, storage, notifications, registration):
        solicitud = _solicitud_borrador()
        storage.guardar_solicitud(solicitud)
        notifications.set_edicion_mock({})

        id_registrado = workflow.retomar_solicitud(solicitud.id, "pablo")

        assert id_registrado == "STUB-test-001"
        solicitud_final = storage.solicitudes[solicitud.id]
        assert solicitud_final.estado == EstadoSolicitud.COMPLETADA

    def test_retomar_con_campos_editados_actualiza_solicitud(self, workflow, storage, notifications):
        solicitud = _solicitud_borrador()
        storage.guardar_solicitud(solicitud)
        notifications.set_edicion_mock({"nombre_propuesto": "payments-service"})

        workflow.retomar_solicitud(solicitud.id, "pablo")

        solicitud_final = storage.solicitudes[solicitud.id]
        assert solicitud_final.nombre_propuesto == "payments-service"

    def test_retomar_registra_evento_editor(self, workflow, storage, notifications):
        solicitud = _solicitud_borrador()
        storage.guardar_solicitud(solicitud)
        notifications.set_edicion_mock({})

        workflow.retomar_solicitud(solicitud.id, "pablo")

        eventos_editor = [e for e in storage.eventos if e.rol == "editor"]
        assert len(eventos_editor) >= 1


class TestRetormarSolicitudValidaciones:
    def test_lanza_no_retomable_si_estado_no_es_borrador(self, workflow, storage, notifications):
        solicitud = _solicitud_borrador()
        solicitud.transicionar_a(EstadoSolicitud.EN_VALIDACION)
        storage.guardar_solicitud(solicitud)

        with pytest.raises(SolicitudNoRetomable):
            workflow.retomar_solicitud(solicitud.id, "pablo")

    def test_lanza_no_retomable_si_solicitante_no_coincide(self, workflow, storage, notifications):
        solicitud = _solicitud_borrador(solicitante="pablo")
        storage.guardar_solicitud(solicitud)

        with pytest.raises(SolicitudNoRetomable):
            workflow.retomar_solicitud(solicitud.id, "otro-usuario")

    def test_lanza_key_error_si_solicitud_no_existe(self, workflow):
        with pytest.raises(KeyError):
            workflow.retomar_solicitud("id-inexistente", "pablo")
