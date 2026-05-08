from main import _parsear_campos_modal, _validar_campos_modal


def _make_values(
    tipo="aplicacion",
    nombre="payments-gateway",
    proposito="Procesa pagos de clientes",
    stack="python, fastapi",
    dueno="jdoe",
    area="",
):
    return {
        "tipo_block": {"tipo_input": {"selected_option": {"value": tipo}}},
        "nombre_block": {"nombre_input": {"value": nombre}},
        "proposito_block": {"proposito_input": {"value": proposito}},
        "stack_block": {"stack_input": {"value": stack}},
        "dueno_block": {"dueno_input": {"value": dueno}},
        "area_block": {"area_input": {"value": area}},
    }


def test_parsear_normaliza_nombre():
    campos = _parsear_campos_modal(_make_values(nombre="Payments Gateway"))
    assert campos["nombre_propuesto"] == "payments-gateway"


def test_parsear_normaliza_stack():
    campos = _parsear_campos_modal(_make_values(stack="Python, FastAPI,  PostgreSQL"))
    assert campos["stack_declarado"] == ["python", "fastapi", "postgresql"]


def test_parsear_strip_arroba_dueno():
    campos = _parsear_campos_modal(_make_values(dueno="@jdoe"))
    assert campos["dueno_tecnico"] == "jdoe"


def test_parsear_area_vacia_es_none():
    for valor in ("", "ninguna", "no", "none", "-"):
        campos = _parsear_campos_modal(_make_values(area=valor))
        assert campos["area_negocio"] is None, f"falló con: {valor!r}"


def test_parsear_area_con_valor():
    campos = _parsear_campos_modal(_make_values(area="Pagos"))
    assert campos["area_negocio"] == "Pagos"


def test_validar_sin_errores():
    errores = _validar_campos_modal({
        "nombre_propuesto": "payments-gateway",
        "stack_declarado": ["python"],
    })
    assert errores == {}


def test_validar_nombre_vacio():
    errores = _validar_campos_modal({"nombre_propuesto": "", "stack_declarado": ["python"]})
    assert "nombre_block" in errores


def test_validar_stack_vacio():
    errores = _validar_campos_modal({"nombre_propuesto": "payments-gateway", "stack_declarado": []})
    assert "stack_block" in errores
