import pytest
from robok.domain.models import Decision, EstadoSolicitud, Propuesta, ResultadoValidacion, Solicitud
from robok.domain.ports import NotificationPort
from robok.domain.workflow import Workflow, SolicitudRechazada, SolicitudRequiereModificaciones
from tests.domain.conftest import LLMPortMock, StoragePortMock, NotificationPortMock, RegistrationPortMock


def _decision(accion: str, observaciones: str = "") -> Decision:
    return Decision(propuesta_id="p1", accion=accion, arquitecto_id="arch", observaciones=observaciones)


class NotificationConDecision(NotificationPortMock):
    """Mock que devuelve una decisión configurable en solicitar_decision."""

    def __init__(self, decision: Decision):
        super().__init__()
        self._decision = decision

    def solicitar_decision(self, propuesta: Propuesta) -> Decision:
        return self._decision


def _workflow(decision: Decision, similares=None, debe_fallar=False):
    return Workflow(
        llm=LLMPortMock(),
        storage=StoragePortMock(similares=similares or []),
        notifications=NotificationConDecision(decision),
        registration=RegistrationPortMock(debe_fallar=debe_fallar),
    )


def _solicitud_completa() -> Solicitud:
    return Solicitud(
        solicitante="pablo",
        canal_origen="cli:test",
        tipo="aplicacion",
        nombre_propuesto="payments-gateway",
        proposito="Centraliza pagos",
        stack_declarado=["python", "fastapi"],
        dueno_tecnico="jsmith",
    )


def test_happy_path_retorna_id():
    wf = _workflow(_decision("aprobar"))
    id_reg = wf.procesar_solicitud(_solicitud_completa())
    assert id_reg.startswith("STUB-")


def test_happy_path_estado_final_completada():
    storage = StoragePortMock()
    wf = Workflow(
        llm=LLMPortMock(),
        storage=storage,
        notifications=NotificationConDecision(_decision("aprobar")),
        registration=RegistrationPortMock(),
    )
    s = _solicitud_completa()
    wf.procesar_solicitud(s)
    assert s.estado == EstadoSolicitud.COMPLETADA


def test_rechazo_lanza_excepcion():
    wf = _workflow(_decision("rechazar", observaciones="Ya existe"))
    with pytest.raises(SolicitudRechazada) as exc:
        wf.procesar_solicitud(_solicitud_completa())
    assert "Ya existe" in exc.value.motivo


def test_modificar_lanza_excepcion():
    wf = _workflow(_decision("modificar", observaciones="Cambiar nombre"))
    with pytest.raises(SolicitudRequiereModificaciones) as exc:
        wf.procesar_solicitud(_solicitud_completa())
    assert "Cambiar nombre" in exc.value.observaciones


def test_notifica_solicitante_al_completar():
    notifications = NotificationConDecision(_decision("aprobar"))
    wf = Workflow(
        llm=LLMPortMock(),
        storage=StoragePortMock(),
        notifications=notifications,
        registration=RegistrationPortMock(),
    )
    wf.procesar_solicitud(_solicitud_completa())
    assert any("listo" in n["mensaje"].lower() for n in notifications.notificaciones)


def test_traza_decision_del_aprobador():
    storage = StoragePortMock()
    wf = Workflow(
        llm=LLMPortMock(),
        storage=storage,
        notifications=NotificationConDecision(_decision("aprobar")),
        registration=RegistrationPortMock(),
    )
    wf.procesar_solicitud(_solicitud_completa())
    assert any(e.rol == "aprobador" for e in storage.eventos)


def test_modificar_regresa_estado_a_borrador():
    s = _solicitud_completa()
    wf = _workflow(_decision("modificar", observaciones="Cambiar nombre"))
    with pytest.raises(SolicitudRequiereModificaciones):
        wf.procesar_solicitud(s)
    assert s.estado == EstadoSolicitud.BORRADOR


def test_rechazo_cierra_estado_como_rechazada():
    s = _solicitud_completa()
    wf = _workflow(_decision("rechazar", observaciones="Duplicado existente"))
    with pytest.raises(SolicitudRechazada):
        wf.procesar_solicitud(s)
    assert s.estado == EstadoSolicitud.RECHAZADA


def test_modificar_notifica_solicitante_con_observaciones():
    notifications = NotificationConDecision(_decision("modificar", observaciones="Falta el área de negocio"))
    wf = Workflow(
        llm=LLMPortMock(),
        storage=StoragePortMock(),
        notifications=notifications,
        registration=RegistrationPortMock(),
    )
    with pytest.raises(SolicitudRequiereModificaciones):
        wf.procesar_solicitud(_solicitud_completa())
    assert any("ajustes" in n["mensaje"].lower() for n in notifications.notificaciones)


def test_rechazo_notifica_solicitante_con_motivo():
    notifications = NotificationConDecision(_decision("rechazar", observaciones="Ya existe APP-payments-core"))
    wf = Workflow(
        llm=LLMPortMock(),
        storage=StoragePortMock(),
        notifications=notifications,
        registration=RegistrationPortMock(),
    )
    with pytest.raises(SolicitudRechazada):
        wf.procesar_solicitud(_solicitud_completa())
    assert any("rechazada" in n["mensaje"].lower() for n in notifications.notificaciones)
