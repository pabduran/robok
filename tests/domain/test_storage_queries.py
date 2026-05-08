from robok.domain.models import EstadoSolicitud, Solicitud
from tests.domain.conftest import StoragePortMock, RegistrationPortMock, NotificationPortMock, LLMPortMock
from robok.domain.workflow import Workflow


def _solicitud(nombre: str, solicitante: str = "pablo") -> Solicitud:
    return Solicitud(
        solicitante=solicitante,
        canal_origen="cli:test",
        tipo="aplicacion",
        nombre_propuesto=nombre,
        proposito="Propósito de prueba",
        stack_declarado=["python"],
        dueno_tecnico="jsmith",
    )


def _guardar_en_estado(storage: StoragePortMock, sol: Solicitud, estado: EstadoSolicitud) -> Solicitud:
    sol.estado = estado
    storage.guardar_solicitud(sol)
    return sol


def test_listar_sin_filtro_retorna_todas():
    storage = StoragePortMock()
    s1 = _guardar_en_estado(storage, _solicitud("app-uno"), EstadoSolicitud.COMPLETADA)
    s2 = _guardar_en_estado(storage, _solicitud("app-dos"), EstadoSolicitud.RECHAZADA)
    resultado = storage.listar_solicitudes(limite=10)
    ids = [s.id for s in resultado]
    assert s1.id in ids
    assert s2.id in ids


def test_listar_con_filtro_estado():
    storage = StoragePortMock()
    completada = _guardar_en_estado(storage, _solicitud("app-completada"), EstadoSolicitud.COMPLETADA)
    _guardar_en_estado(storage, _solicitud("app-rechazada"), EstadoSolicitud.RECHAZADA)
    resultado = storage.listar_solicitudes(estado_filtro="completada")
    assert all(s.estado == EstadoSolicitud.COMPLETADA for s in resultado)
    assert any(s.id == completada.id for s in resultado)


def test_listar_respeta_limite():
    storage = StoragePortMock()
    for i in range(5):
        _guardar_en_estado(storage, _solicitud(f"app-{i}"), EstadoSolicitud.COMPLETADA)
    resultado = storage.listar_solicitudes(limite=3)
    assert len(resultado) <= 3


def test_listar_filtra_por_solicitante():
    storage = StoragePortMock()
    mia = _guardar_en_estado(storage, _solicitud("app-mia", solicitante="user-mia"), EstadoSolicitud.COMPLETADA)
    _guardar_en_estado(storage, _solicitud("app-otro", solicitante="user-otro"), EstadoSolicitud.COMPLETADA)
    resultado = storage.listar_solicitudes(solicitante_filtro="user-mia")
    assert all(s.solicitante == "user-mia" for s in resultado)
    assert any(s.id == mia.id for s in resultado)


def test_historial_completo_retorna_solicitud_y_eventos():
    storage = StoragePortMock()
    from robok.domain.roles.intake import IntakeRole
    from robok.domain.roles.validator import ValidatorRole
    sol = _solicitud("payments-gateway")
    IntakeRole().procesar(sol, storage)
    ValidatorRole().procesar(sol, storage)
    solicitud_recuperada, eventos = storage.obtener_historial_completo(sol.id)
    assert solicitud_recuperada.id == sol.id
    assert len(eventos) >= 2


def test_historial_completo_eventos_ordenados_por_timestamp():
    storage = StoragePortMock()
    from robok.domain.roles.intake import IntakeRole
    from robok.domain.roles.validator import ValidatorRole
    sol = _solicitud("tech-gateway")
    IntakeRole().procesar(sol, storage)
    ValidatorRole().procesar(sol, storage)
    _, eventos = storage.obtener_historial_completo(sol.id)
    timestamps = [e.timestamp for e in eventos]
    assert timestamps == sorted(timestamps)


def test_historial_completo_incluye_accion_intake():
    storage = StoragePortMock()
    from robok.domain.roles.intake import IntakeRole
    sol = _solicitud("payments-v2")
    IntakeRole().procesar(sol, storage)
    _, eventos = storage.obtener_historial_completo(sol.id)
    assert any(e.accion == "solicitud_normalizada" for e in eventos)
