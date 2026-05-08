from __future__ import annotations
from typing import Optional
import pytest
from robok.domain.ports import LLMPort, StoragePort, NotificationPort, RegistrationSystemPort
from robok.domain.models import Solicitud, Propuesta, EventoTraza, CriteriosArquitectura


class LLMPortMock(LLMPort):
    def __init__(self, respuesta: str = "respuesta mock"):
        self.respuesta = respuesta
        self.llamadas: list[dict] = []

    def completar(self, prompt: str, contexto: dict) -> str:
        self.llamadas.append({"prompt": prompt, "contexto": contexto})
        return self.respuesta


class StoragePortMock(StoragePort):
    def __init__(self, similares: Optional[list[str]] = None):
        self.solicitudes: dict[str, Solicitud] = {}
        self.eventos: list[EventoTraza] = []
        self.similares = similares or []
        self._criterios = CriteriosArquitectura(
            stacks_aprobados=["python", "fastapi", "postgresql", "react", "typescript"],
            prefijos_por_tipo={"aplicacion": "APP", "tecnologia": "TECH"},
            dominios_negocio=["finanzas", "pagos", "clientes", "operaciones"],
            longitud_max_nombre=40,
            separador_naming="-",
        )

    def guardar_solicitud(self, solicitud: Solicitud) -> None:
        self.solicitudes[solicitud.id] = solicitud

    def obtener_solicitud(self, id: str) -> Solicitud:
        return self.solicitudes[id]

    def registrar_evento(self, evento: EventoTraza) -> None:
        self.eventos.append(evento)

    def obtener_criterios(self) -> CriteriosArquitectura:
        return self._criterios

    def buscar_registros_similares(self, nombre: str) -> list[str]:
        return self.similares

    def listar_solicitudes(self, limite: int = 10, estado_filtro: str | None = None, solicitante_filtro: str | None = None) -> list:
        result = list(self.solicitudes.values())
        if estado_filtro:
            result = [s for s in result if s.estado.value == estado_filtro]
        if solicitante_filtro:
            result = [s for s in result if s.solicitante == solicitante_filtro]
        return result[:limite]

    def obtener_historial_completo(self, solicitud_id: str) -> tuple:
        solicitud = self.solicitudes[solicitud_id]
        eventos = [e for e in self.eventos if e.solicitud_id == solicitud_id]
        return solicitud, sorted(eventos, key=lambda e: e.timestamp)

    def listar_borradores_de_solicitante(self, solicitante_id: str) -> list:
        from robok.domain.models import EstadoSolicitud
        return [
            s for s in self.solicitudes.values()
            if s.solicitante == solicitante_id and s.estado == EstadoSolicitud.BORRADOR
        ]


class NotificationPortMock(NotificationPort):
    def __init__(self):
        self.propuestas_enviadas: list[Propuesta] = []
        self.notificaciones: list[dict] = []
        self._campos_edicion_mock: dict = {}

    def enviar_propuesta_a_arquitecto(self, propuesta: Propuesta) -> None:
        self.propuestas_enviadas.append(propuesta)

    def notificar_solicitante(self, solicitud_id: str, mensaje: str) -> None:
        self.notificaciones.append({"solicitud_id": solicitud_id, "mensaje": mensaje})

    def solicitar_decision(self, propuesta: Propuesta):
        from robok.domain.models import Decision
        return Decision(propuesta_id=propuesta.id, accion="aprobar", arquitecto_id="mock-arch")

    def solicitar_edicion(self, solicitud, feedback_previo: str) -> dict:
        return self._campos_edicion_mock

    def set_edicion_mock(self, campos: dict) -> None:
        self._campos_edicion_mock = campos


class RegistrationPortMock(RegistrationSystemPort):
    def __init__(self, id_retornado: str = "STUB-test-001", debe_fallar: bool = False):
        self.id_retornado = id_retornado
        self.debe_fallar = debe_fallar
        self.registros_ejecutados: list[Propuesta] = []

    def ejecutar_registro(self, propuesta: Propuesta) -> str:
        if self.debe_fallar:
            raise RuntimeError("Sistema de registro no disponible")
        self.registros_ejecutados.append(propuesta)
        return self.id_retornado


@pytest.fixture
def llm_mock():
    return LLMPortMock()


@pytest.fixture
def storage_mock():
    return StoragePortMock()


@pytest.fixture
def notification_mock():
    return NotificationPortMock()


@pytest.fixture
def registration_mock():
    return RegistrationPortMock()
