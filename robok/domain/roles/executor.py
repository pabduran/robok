from __future__ import annotations
from robok.domain.models import Decision, EstadoSolicitud, EventoTraza, Propuesta, Solicitud
from robok.domain.ports import NotificationPort, RegistrationSystemPort, StoragePort


class RegistroFallido(Exception):
    pass


class ExecutorRole:
    """Ejecuta el registro una vez aprobado. Persiste el resultado y notifica al solicitante."""

    def procesar(
        self,
        propuesta: Propuesta,
        decision: Decision,
        solicitud: Solicitud,
        storage: StoragePort,
        registration: RegistrationSystemPort,
        notifications: NotificationPort,
    ) -> str:
        solicitud.transicionar_a(EstadoSolicitud.EJECUTANDO)
        storage.guardar_solicitud(solicitud)

        try:
            id_registrado = registration.ejecutar_registro(propuesta)
        except Exception as exc:
            solicitud.transicionar_a(EstadoSolicitud.RECHAZADA)
            storage.guardar_solicitud(solicitud)
            storage.registrar_evento(EventoTraza(
                solicitud_id=solicitud.id,
                rol="ejecutor",
                accion="registro_fallido",
                payload={"error": str(exc)},
            ))
            raise RegistroFallido(str(exc)) from exc

        solicitud.transicionar_a(EstadoSolicitud.COMPLETADA)
        solicitud.id_registrado = id_registrado
        storage.guardar_solicitud(solicitud)
        storage.registrar_evento(EventoTraza(
            solicitud_id=solicitud.id,
            rol="ejecutor",
            accion="registro_completado",
            payload={
                "id_registrado": id_registrado,
                "aprobado_por": decision.arquitecto_id,
            },
        ))
        notifications.notificar_solicitante(
            solicitud.id,
            f"Tu ID está listo: {id_registrado}",
        )
        return id_registrado
