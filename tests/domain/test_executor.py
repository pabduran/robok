from robok.domain.models import Decision, EstadoSolicitud, Propuesta, Solicitud
from robok.domain.roles.executor import ExecutorRole, RegistroFallido
from tests.domain.conftest import NotificationPortMock, RegistrationPortMock, StoragePortMock
import pytest


def _propuesta(solicitud_id: str) -> Propuesta:
    return Propuesta(solicitud_id=solicitud_id, nombre_normalizado="APP-payments-gateway", validaciones=[])


def _solicitud() -> Solicitud:
    sol = Solicitud(
        solicitante="pablo",
        canal_origen="cli:test",
        tipo="aplicacion",
        nombre_propuesto="payments-gateway",
        proposito="Centraliza pagos",
        stack_declarado=["python"],
        dueno_tecnico="jsmith",
    )
    sol.transicionar_a(EstadoSolicitud.EN_VALIDACION)
    sol.transicionar_a(EstadoSolicitud.PENDIENTE_APROBACION)
    return sol


def _decision(propuesta_id: str) -> Decision:
    return Decision(propuesta_id=propuesta_id, accion="aprobar", arquitecto_id="arch")


def test_ejecucion_exitosa_retorna_id():
    sol = _solicitud()
    prop = _propuesta(sol.id)
    id_reg = ExecutorRole().procesar(
        prop, _decision(prop.id), sol,
        StoragePortMock(), RegistrationPortMock(id_retornado="STUB-xyz"), NotificationPortMock(),
    )
    assert id_reg == "STUB-xyz"


def test_ejecucion_exitosa_estado_completada():
    sol = _solicitud()
    prop = _propuesta(sol.id)
    ExecutorRole().procesar(
        prop, _decision(prop.id), sol,
        StoragePortMock(), RegistrationPortMock(), NotificationPortMock(),
    )
    assert sol.estado == EstadoSolicitud.COMPLETADA


def test_ejecucion_exitosa_registra_evento_traza():
    sol = _solicitud()
    prop = _propuesta(sol.id)
    storage = StoragePortMock()
    ExecutorRole().procesar(
        prop, _decision(prop.id), sol,
        storage, RegistrationPortMock(), NotificationPortMock(),
    )
    assert any(e.accion == "registro_completado" for e in storage.eventos)


def test_ejecucion_exitosa_notifica_solicitante():
    sol = _solicitud()
    prop = _propuesta(sol.id)
    notifications = NotificationPortMock()
    ExecutorRole().procesar(
        prop, _decision(prop.id), sol,
        StoragePortMock(), RegistrationPortMock(), notifications,
    )
    assert any("listo" in n["mensaje"].lower() for n in notifications.notificaciones)


def test_fallo_downstream_lanza_registro_fallido():
    sol = _solicitud()
    prop = _propuesta(sol.id)
    with pytest.raises(RegistroFallido):
        ExecutorRole().procesar(
            prop, _decision(prop.id), sol,
            StoragePortMock(), RegistrationPortMock(debe_fallar=True), NotificationPortMock(),
        )


def test_fallo_downstream_estado_rechazada():
    sol = _solicitud()
    prop = _propuesta(sol.id)
    with pytest.raises(RegistroFallido):
        ExecutorRole().procesar(
            prop, _decision(prop.id), sol,
            StoragePortMock(), RegistrationPortMock(debe_fallar=True), NotificationPortMock(),
        )
    assert sol.estado == EstadoSolicitud.RECHAZADA


def test_fallo_downstream_registra_evento_error():
    sol = _solicitud()
    prop = _propuesta(sol.id)
    storage = StoragePortMock()
    with pytest.raises(RegistroFallido):
        ExecutorRole().procesar(
            prop, _decision(prop.id), sol,
            storage, RegistrationPortMock(debe_fallar=True), NotificationPortMock(),
        )
    assert any(e.accion == "registro_fallido" for e in storage.eventos)
