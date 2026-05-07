from robok.domain.models import EstadoSolicitud, Solicitud
from robok.domain.roles.validator import ValidatorRole
from tests.domain.conftest import StoragePortMock


def solicitud_en_validacion(**kwargs) -> Solicitud:
    defaults = dict(
        solicitante="pablo",
        canal_origen="cli:test",
        tipo="aplicacion",
        nombre_propuesto="payments-gateway",
        proposito="Centraliza pagos",
        stack_declarado=["python", "fastapi"],
        dueno_tecnico="jsmith",
        estado=EstadoSolicitud.EN_VALIDACION,
    )
    defaults.update(kwargs)
    return Solicitud(**defaults)


def test_propuesta_sin_alertas():
    storage = StoragePortMock(similares=[])
    s = solicitud_en_validacion()
    propuesta = ValidatorRole().procesar(s, storage)
    assert not propuesta.tiene_alertas
    assert all(v.paso for v in propuesta.validaciones)


def test_nombre_normalizado_incluye_prefijo():
    storage = StoragePortMock()
    s = solicitud_en_validacion(tipo="aplicacion", nombre_propuesto="payments-gateway")
    propuesta = ValidatorRole().procesar(s, storage)
    assert propuesta.nombre_normalizado.startswith("APP-")


def test_alerta_duplicado():
    storage = StoragePortMock(similares=["APP-payments-core"])
    s = solicitud_en_validacion()
    propuesta = ValidatorRole().procesar(s, storage)
    assert propuesta.tiene_alertas
    dup = next(v for v in propuesta.validaciones if v.tipo == "duplicado")
    assert not dup.paso
    assert "APP-payments-core" in dup.ids_similares


def test_alerta_stack_no_aprobado():
    storage = StoragePortMock()
    s = solicitud_en_validacion(stack_declarado=["cobol", "python"])
    propuesta = ValidatorRole().procesar(s, storage)
    stack_val = next(v for v in propuesta.validaciones if v.tipo == "stack")
    assert not stack_val.paso
    assert "cobol" in stack_val.detalle


def test_stack_valido_pasa():
    storage = StoragePortMock()
    s = solicitud_en_validacion(stack_declarado=["python", "fastapi"])
    propuesta = ValidatorRole().procesar(s, storage)
    stack_val = next(v for v in propuesta.validaciones if v.tipo == "stack")
    assert stack_val.paso


def test_transiciona_a_pendiente_aprobacion():
    storage = StoragePortMock()
    s = solicitud_en_validacion()
    ValidatorRole().procesar(s, storage)
    assert s.estado == EstadoSolicitud.PENDIENTE_APROBACION


def test_registra_evento_propuesta_generada():
    storage = StoragePortMock()
    s = solicitud_en_validacion()
    ValidatorRole().procesar(s, storage)
    assert any(e.accion == "propuesta_generada" for e in storage.eventos)


# --- T033: alertas arquitectónicas ---

def test_duplicado_similitud_parcial():
    # "payment-gateway" es similar a "payments-gateway" — debe detectarse
    storage = StoragePortMock(similares=["APP-payments-gateway"])
    s = solicitud_en_validacion(nombre_propuesto="payment-gateway")
    propuesta = ValidatorRole().procesar(s, storage)
    dup = next(v for v in propuesta.validaciones if v.tipo == "duplicado")
    assert not dup.paso
    assert "APP-payments-gateway" in dup.ids_similares


def test_multiples_stacks_algunos_invalidos():
    storage = StoragePortMock()
    s = solicitud_en_validacion(stack_declarado=["python", "cobol", "fastapi", "fortran"])
    propuesta = ValidatorRole().procesar(s, storage)
    stack_val = next(v for v in propuesta.validaciones if v.tipo == "stack")
    assert not stack_val.paso
    assert "cobol" in stack_val.detalle
    assert "fortran" in stack_val.detalle
    # python y fastapi son válidos — no deben aparecer en el detalle de error
    assert "python" not in stack_val.detalle


def test_stack_invalido_incluye_sugerencia():
    storage = StoragePortMock()
    # "postgre" es similar a "postgresql" — debe sugerir el correcto
    s = solicitud_en_validacion(stack_declarado=["postgre"])
    propuesta = ValidatorRole().procesar(s, storage)
    stack_val = next(v for v in propuesta.validaciones if v.tipo == "stack")
    assert not stack_val.paso
    assert "postgresql" in stack_val.detalle


def test_alertas_combinadas_duplicado_y_stack():
    storage = StoragePortMock(similares=["APP-payments-core"])
    s = solicitud_en_validacion(stack_declarado=["cobol", "python"])
    propuesta = ValidatorRole().procesar(s, storage)
    assert propuesta.tiene_alertas
    tipos_con_alerta = [v.tipo for v in propuesta.validaciones if not v.paso]
    assert "duplicado" in tipos_con_alerta
    assert "stack" in tipos_con_alerta
