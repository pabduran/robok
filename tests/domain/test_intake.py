from robok.domain.models import EstadoSolicitud, Solicitud
from robok.domain.roles.intake import CamposIncompletos, IntakeRole, TipoInvalido
import pytest


def solicitud_completa(**kwargs) -> Solicitud:
    defaults = dict(
        solicitante="pablo",
        canal_origen="cli:test",
        tipo="aplicacion",
        nombre_propuesto="payments-gateway",
        proposito="Centraliza pagos",
        stack_declarado=["python", "fastapi"],
        dueno_tecnico="jsmith",
    )
    defaults.update(kwargs)
    return Solicitud(**defaults)


def test_normaliza_nombre(storage_mock):
    s = solicitud_completa(nombre_propuesto="  Payments Gateway  ")
    IntakeRole().procesar(s, storage_mock)
    assert s.nombre_propuesto == "payments-gateway"


def test_normaliza_stack(storage_mock):
    s = solicitud_completa(stack_declarado=["  Python ", "FASTAPI"])
    IntakeRole().procesar(s, storage_mock)
    assert s.stack_declarado == ["python", "fastapi"]


def test_normaliza_dueno_quita_arroba(storage_mock):
    s = solicitud_completa(dueno_tecnico="@jsmith")
    IntakeRole().procesar(s, storage_mock)
    assert s.dueno_tecnico == "jsmith"


def test_transiciona_a_en_validacion(storage_mock):
    s = solicitud_completa()
    IntakeRole().procesar(s, storage_mock)
    assert s.estado == EstadoSolicitud.EN_VALIDACION


def test_registra_evento_de_traza(storage_mock):
    s = solicitud_completa()
    IntakeRole().procesar(s, storage_mock)
    assert any(e.accion == "solicitud_normalizada" for e in storage_mock.eventos)


def test_falla_si_nombre_faltante(storage_mock):
    s = solicitud_completa(nombre_propuesto=None)
    with pytest.raises(CamposIncompletos) as exc:
        IntakeRole().procesar(s, storage_mock)
    assert "nombre_propuesto" in exc.value.campos


def test_falla_si_stack_vacio(storage_mock):
    s = solicitud_completa(stack_declarado=[])
    with pytest.raises(CamposIncompletos) as exc:
        IntakeRole().procesar(s, storage_mock)
    assert "stack_declarado" in exc.value.campos


def test_falla_con_tipo_invalido(storage_mock):
    s = solicitud_completa(tipo="microservicio")
    with pytest.raises(TipoInvalido):
        IntakeRole().procesar(s, storage_mock)
