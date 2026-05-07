from __future__ import annotations
import logging
from robok.domain.models import EstadoSolicitud, EventoTraza, Solicitud
from robok.domain.ports import LLMPort, NotificationPort, RegistrationSystemPort, StoragePort
from robok.domain.roles.intake import IntakeRole
from robok.domain.roles.validator import ValidatorRole
from robok.domain.roles.executor import ExecutorRole
from robok.domain.roles.editor import EditorRole

logger = logging.getLogger(__name__)


class SolicitudRechazada(Exception):
    def __init__(self, motivo: str):
        self.motivo = motivo
        super().__init__(f"Solicitud rechazada: {motivo}")


class SolicitudRequiereModificaciones(Exception):
    def __init__(self, observaciones: str):
        self.observaciones = observaciones
        super().__init__(f"Requiere modificaciones: {observaciones}")


class SolicitudNoRetomable(Exception):
    def __init__(self, motivo: str):
        self.motivo = motivo
        super().__init__(f"Solicitud no retomable: {motivo}")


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
        self._editor = EditorRole()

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

    def retomar_solicitud(self, solicitud_id: str, solicitante_id: str) -> str:
        """Carga un borrador existente, conduce la edición y reinicia el flujo completo.

        Retorna el ID registrado (igual que procesar_solicitud).
        Lanza SolicitudNoRetomable si la solicitud no está en BORRADOR o no pertenece al solicitante.
        Lanza SolicitudRechazada o SolicitudRequiereModificaciones según la decisión del arquitecto.
        """
        solicitud = self._storage.obtener_solicitud(solicitud_id)

        if solicitud.estado != EstadoSolicitud.BORRADOR:
            raise SolicitudNoRetomable(
                f"La solicitud '{solicitud_id}' no está en estado borrador (estado: {solicitud.estado.value})"
            )
        if solicitud.solicitante != solicitante_id:
            raise SolicitudNoRetomable(
                f"La solicitud '{solicitud_id}' no pertenece al solicitante '{solicitante_id}'"
            )

        feedback_previo = self._obtener_ultimo_feedback(solicitud_id)
        campos_editados = self._notifications.solicitar_edicion(solicitud, feedback_previo)
        solicitud = self._editor.procesar(solicitud, campos_editados, solicitante_id, self._storage)

        logger.info(
            "Solicitud retomada — solicitud_id=%s solicitante=%s campos_editados=%d",
            solicitud_id,
            solicitante_id,
            len(campos_editados),
        )
        return self._ejecutar_flujo(solicitud)

    def _obtener_ultimo_feedback(self, solicitud_id: str) -> str:
        _, eventos = self._storage.obtener_historial_completo(solicitud_id)
        for evento in reversed(eventos):
            if evento.rol == "aprobador" and evento.accion == "decision_modificar":
                return evento.payload.get("observaciones", "")
        return ""
