from __future__ import annotations
import logging
from robok.domain.models import EstadoSolicitud, EventoTraza, Solicitud
from robok.domain.ports import LLMPort, NotificationPort, RegistrationSystemPort, StoragePort
from robok.domain.roles.intake import IntakeRole
from robok.domain.roles.validator import ValidatorRole
from robok.domain.roles.executor import ExecutorRole

logger = logging.getLogger(__name__)


class SolicitudRechazada(Exception):
    def __init__(self, motivo: str):
        self.motivo = motivo
        super().__init__(f"Solicitud rechazada: {motivo}")


class SolicitudRequiereModificaciones(Exception):
    def __init__(self, observaciones: str):
        self.observaciones = observaciones
        super().__init__(f"Requiere modificaciones: {observaciones}")


class Workflow:
    """Orquesta los 4 roles del flujo de registro arquitectónico.

    Recibe todos los ports por parámetro (dependency injection).
    El dominio nunca instancia adapters concretos.
    """

    def __init__(
        self,
        llm: LLMPort,
        storage: StoragePort,
        notifications: NotificationPort,
        registration: RegistrationSystemPort,
    ):
        self._llm = llm
        self._storage = storage
        self._notifications = notifications
        self._registration = registration
        self._intake = IntakeRole()
        self._validator = ValidatorRole()
        self._executor = ExecutorRole()

    def procesar_solicitud(self, solicitud: Solicitud) -> str:
        """Corre el flujo completo: intake → validación → gate humano → ejecución.

        Retorna el ID registrado.
        Lanza SolicitudRechazada o SolicitudRequiereModificaciones según la decisión.
        """
        logger.info("Iniciando flujo — solicitud_id=%s solicitante=%s", solicitud.id, solicitud.solicitante)
        try:
            return self._ejecutar_flujo(solicitud)
        except (SolicitudRechazada, SolicitudRequiereModificaciones):
            raise
        except Exception as exc:
            logger.error("Error inesperado en flujo — solicitud_id=%s error=%s", solicitud.id, exc)
            try:
                self._storage.registrar_evento(EventoTraza(
                    solicitud_id=solicitud.id,
                    rol="sistema",
                    accion="error_inesperado",
                    payload={
                        "error": str(exc),
                        "tipo": type(exc).__name__,
                        "estado_al_error": solicitud.estado.value,
                    },
                ))
            except Exception:
                pass  # si storage falla, no podemos hacer nada
            raise

    def _ejecutar_flujo(self, solicitud: Solicitud) -> str:
        # Intake
        solicitud = self._intake.procesar(solicitud, self._storage)
        logger.info("Intake completado — nombre=%s estado=%s", solicitud.nombre_propuesto, solicitud.estado.value)

        # Validación
        propuesta = self._validator.procesar(solicitud, self._storage)
        logger.info(
            "Validación completada — nombre_normalizado=%s alertas=%d",
            propuesta.nombre_normalizado,
            len(propuesta.alertas),
        )

        # Gate humano — bloquea hasta recibir la decisión
        try:
            self._notifications.enviar_propuesta_a_arquitecto(propuesta)
            decision = self._notifications.solicitar_decision(propuesta)
        except Exception as exc:
            logger.error("Error en notificación al arquitecto — propuesta_id=%s", propuesta.id)
            self._storage.registrar_evento(EventoTraza(
                solicitud_id=solicitud.id,
                rol="sistema",
                accion="error_notificacion",
                payload={"error": str(exc), "propuesta_id": propuesta.id},
            ))
            raise

        self._storage.registrar_evento(EventoTraza(
            solicitud_id=solicitud.id,
            rol="aprobador",
            accion=f"decision_{decision.accion}",
            payload={
                "arquitecto": decision.arquitecto_id,
                "observaciones": decision.observaciones,
            },
        ))
        logger.info("Decisión recibida — accion=%s arquitecto=%s", decision.accion, decision.arquitecto_id)

        if decision.accion == "rechazar":
            solicitud.transicionar_a(EstadoSolicitud.RECHAZADA)
            self._storage.guardar_solicitud(solicitud)
            self._notifications.notificar_solicitante(
                solicitud.id,
                f"Tu solicitud fue rechazada. Motivo: {decision.observaciones}",
            )
            raise SolicitudRechazada(decision.observaciones)

        if decision.accion == "modificar":
            solicitud.transicionar_a(EstadoSolicitud.BORRADOR)
            self._storage.guardar_solicitud(solicitud)
            self._notifications.notificar_solicitante(
                solicitud.id,
                f"Tu solicitud necesita ajustes: {decision.observaciones}",
            )
            raise SolicitudRequiereModificaciones(decision.observaciones)

        # Ejecución
        id_registrado = self._executor.procesar(
            propuesta, decision, solicitud,
            self._storage, self._registration, self._notifications,
        )
        logger.info("Registro completado — id=%s", id_registrado)
        return id_registrado
