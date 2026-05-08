from __future__ import annotations
from abc import ABC, abstractmethod
from .models import Decision, Solicitud, Propuesta, EventoTraza, CriteriosArquitectura


class LLMPort(ABC):
    """Invocación del modelo de lenguaje para los roles Intake y Validador."""

    @abstractmethod
    def completar(self, prompt: str, contexto: dict) -> str: ...


class StoragePort(ABC):
    """Persistencia de solicitudes, trazas y criterios arquitectónicos."""

    @abstractmethod
    def guardar_solicitud(self, solicitud: Solicitud) -> None: ...

    @abstractmethod
    def obtener_solicitud(self, id: str) -> Solicitud: ...

    @abstractmethod
    def registrar_evento(self, evento: EventoTraza) -> None: ...

    @abstractmethod
    def obtener_criterios(self) -> CriteriosArquitectura: ...

    @abstractmethod
    def buscar_registros_similares(self, nombre: str) -> list[str]: ...

    @abstractmethod
    def listar_solicitudes(self, limite: int = 10, estado_filtro: str | None = None, solicitante_filtro: str | None = None) -> list[Solicitud]: ...

    @abstractmethod
    def obtener_historial_completo(self, solicitud_id: str) -> tuple[Solicitud, list[EventoTraza]]: ...

    @abstractmethod
    def listar_borradores_de_solicitante(self, solicitante_id: str) -> list[Solicitud]: ...


class NotificationPort(ABC):
    """Envío de propuestas al arquitecto aprobador y notificaciones al solicitante."""

    @abstractmethod
    def enviar_propuesta_a_arquitecto(self, propuesta: Propuesta) -> None: ...

    @abstractmethod
    def notificar_solicitante(self, solicitud_id: str, mensaje: str) -> None: ...

    @abstractmethod
    def solicitar_decision(self, propuesta: Propuesta) -> Decision:
        """Presenta la propuesta y retorna la Decision del aprobador.

        En CLI: bloquea con input(). En Slack: event-driven (implementación diferente).
        """
        ...

    @abstractmethod
    def solicitar_edicion(self, solicitud: Solicitud, feedback_previo: str) -> dict:
        """Presenta campos actuales + feedback al solicitante y retorna los campos modificados.

        feedback_previo: observaciones del arquitecto del último ciclo, o "" si no hay.
        Retorna dict con subset de campos de Solicitud que el solicitante modificó.
        Claves posibles: tipo, nombre_propuesto, proposito, stack_declarado, dueno_tecnico, area_negocio.
        Campos no modificados NO aparecen en el dict retornado.
        """
        ...


class RegistrationSystemPort(ABC):
    """Ejecución del registro en el sistema downstream una vez aprobado."""

    @abstractmethod
    def ejecutar_registro(self, propuesta: Propuesta) -> str: ...
