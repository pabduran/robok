from __future__ import annotations
import pytest
from robok.domain.models import EstadoSolicitud, Solicitud
from robok.domain.roles.editor import EditorRole, SolicitudNoEditable
from tests.domain.conftest import StoragePortMock


def _solicitud_borrador(solicitante: str = "pablo") -> Solicitud:
    return Solicitud(
        solicitante=solicitante,
        canal_origen="cli:local",
        tipo="aplicacion",
        nombre_propuesto="my-app",
        proposito="app de prueba",
        stack_declarado=["ruby"],
        dueno_tecnico="juan",
    )


@pytest.fixture
def storage():
    return StoragePortMock()


@pytest.fixture
def editor():
    return EditorRole()


class TestEditorRoleCamposModificados:
    def test_aplica_campos_editados_y_registra_traza(self, editor, storage):
        solicitud = _solicitud_borrador()
        storage.guardar_solicitud(solicitud)
        campos = {"nombre_propuesto": "payments-service", "stack_declarado": ["python", "fastapi"]}

        resultado = editor.procesar(solicitud, campos, "pablo", storage)

        assert resultado.nombre_propuesto == "payments-service"
        assert resultado.stack_declarado == ["python", "fastapi"]

        evento = next(e for e in storage.eventos if e.accion == "solicitud_editada")
        assert "nombre_propuesto" in evento.payload["campos_modificados"]
        assert evento.payload["campos_modificados"]["nombre_propuesto"]["antes"] == "my-app"
        assert evento.payload["campos_modificados"]["nombre_propuesto"]["despues"] == "payments-service"

    def test_no_incluye_campos_sin_cambio_en_payload(self, editor, storage):
        solicitud = _solicitud_borrador()
        storage.guardar_solicitud(solicitud)
        campos = {"nombre_propuesto": "payments-service"}

        editor.procesar(solicitud, campos, "pablo", storage)

        evento = next(e for e in storage.eventos if e.accion == "solicitud_editada")
        assert "stack_declarado" not in evento.payload["campos_modificados"]


class TestEditorRoleSinCambios:
    def test_sin_cambios_registra_evento_sin_cambios(self, editor, storage):
        solicitud = _solicitud_borrador()
        storage.guardar_solicitud(solicitud)

        editor.procesar(solicitud, {}, "pablo", storage)

        assert any(e.accion == "solicitud_sin_cambios" for e in storage.eventos)
        assert not any(e.accion == "solicitud_editada" for e in storage.eventos)

    def test_sin_cambios_no_modifica_la_solicitud(self, editor, storage):
        solicitud = _solicitud_borrador()
        nombre_original = solicitud.nombre_propuesto
        storage.guardar_solicitud(solicitud)

        resultado = editor.procesar(solicitud, {}, "pablo", storage)

        assert resultado.nombre_propuesto == nombre_original


class TestEditorRoleOwnership:
    def test_rechaza_si_solicitante_no_coincide(self, editor, storage):
        solicitud = _solicitud_borrador(solicitante="pablo")
        storage.guardar_solicitud(solicitud)

        with pytest.raises(SolicitudNoEditable, match="no pertenece"):
            editor.procesar(solicitud, {"nombre_propuesto": "otro"}, "otro-usuario", storage)

    def test_rechaza_si_estado_no_es_borrador(self, editor, storage):
        solicitud = _solicitud_borrador()
        solicitud.transicionar_a(EstadoSolicitud.EN_VALIDACION)
        storage.guardar_solicitud(solicitud)

        with pytest.raises(SolicitudNoEditable, match="borrador"):
            editor.procesar(solicitud, {}, "pablo", storage)
