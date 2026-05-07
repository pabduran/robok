from __future__ import annotations
from robok.domain.models import EstadoSolicitud, EventoTraza, Solicitud
from robok.domain.ports import StoragePort


class SolicitudNoEditable(Exception):
    pass


CAMPOS_EDITABLES = ["tipo", "nombre_propuesto", "proposito", "stack_declarado", "dueno_tecnico", "area_negocio"]


class EditorRole:
    """Aplica campos editados a una solicitud en BORRADOR y registra la traza del cambio."""

    def procesar(
        self,
        solicitud: Solicitud,
        campos_editados: dict,
        solicitante_id: str,
        storage: StoragePort,
    ) -> Solicitud:
        if solicitud.solicitante != solicitante_id:
            raise SolicitudNoEditable(
                f"La solicitud no pertenece al solicitante '{solicitante_id}'"
            )
        if solicitud.estado != EstadoSolicitud.BORRADOR:
            raise SolicitudNoEditable(
                f"La solicitud no está en estado borrador (estado actual: {solicitud.estado.value})"
            )

        if not campos_editados:
            storage.registrar_evento(EventoTraza(
                solicitud_id=solicitud.id,
                rol="editor",
                accion="solicitud_sin_cambios",
                payload={},
            ))
            return solicitud

        campos_modificados: dict = {}
        for campo in CAMPOS_EDITABLES:
            if campo not in campos_editados:
                continue
            valor_antes = getattr(solicitud, campo)
            valor_despues = campos_editados[campo]
            if valor_antes != valor_despues:
                campos_modificados[campo] = {"antes": valor_antes, "despues": valor_despues}
                setattr(solicitud, campo, valor_despues)

        storage.registrar_evento(EventoTraza(
            solicitud_id=solicitud.id,
            rol="editor",
            accion="solicitud_editada",
            payload={"campos_modificados": campos_modificados},
        ))
        return solicitud
