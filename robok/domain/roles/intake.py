from __future__ import annotations
from robok.domain.models import EstadoSolicitud, EventoTraza, Solicitud
from robok.domain.ports import StoragePort


CAMPOS_REQUERIDOS = ["tipo", "nombre_propuesto", "proposito", "dueno_tecnico"]
TIPOS_VALIDOS = {"aplicacion", "tecnologia"}


class CamposIncompletos(Exception):
    def __init__(self, campos: list[str]):
        self.campos = campos
        super().__init__(f"Campos faltantes: {', '.join(campos)}")


class TipoInvalido(Exception):
    pass


class IntakeRole:
    """Normaliza y valida completitud de la solicitud.

    No requiere LLM para el flujo CLI — los campos llegan estructurados.
    Para el flujo Slack (texto libre), el LLM extrae los campos antes
    de llamar a este rol.
    """

    def procesar(self, solicitud: Solicitud, storage: StoragePort) -> Solicitud:
        solicitud = self._normalizar(solicitud)
        self._validar_tipo(solicitud)
        faltantes = self._campos_faltantes(solicitud)
        if faltantes:
            raise CamposIncompletos(faltantes)

        solicitud.transicionar_a(EstadoSolicitud.EN_VALIDACION)
        storage.guardar_solicitud(solicitud)
        storage.registrar_evento(EventoTraza(
            solicitud_id=solicitud.id,
            rol="intake",
            accion="solicitud_normalizada",
            payload={
                "tipo": solicitud.tipo,
                "nombre_propuesto": solicitud.nombre_propuesto,
                "stack": solicitud.stack_declarado,
            },
        ))
        return solicitud

    def _normalizar(self, solicitud: Solicitud) -> Solicitud:
        if solicitud.tipo:
            solicitud.tipo = solicitud.tipo.strip().lower()
        if solicitud.nombre_propuesto:
            solicitud.nombre_propuesto = (
                solicitud.nombre_propuesto.strip().lower().replace(" ", "-")
            )
        if solicitud.proposito:
            solicitud.proposito = solicitud.proposito.strip()
        if solicitud.dueno_tecnico:
            solicitud.dueno_tecnico = solicitud.dueno_tecnico.strip().lstrip("@")
        if solicitud.stack_declarado:
            solicitud.stack_declarado = [
                s.strip().lower() for s in solicitud.stack_declarado if s.strip()
            ]
        return solicitud

    def _validar_tipo(self, solicitud: Solicitud) -> None:
        if solicitud.tipo and solicitud.tipo not in TIPOS_VALIDOS:
            raise TipoInvalido(
                f"Tipo '{solicitud.tipo}' no válido. Debe ser: {', '.join(TIPOS_VALIDOS)}"
            )

    def _campos_faltantes(self, solicitud: Solicitud) -> list[str]:
        faltantes = []
        for campo in CAMPOS_REQUERIDOS:
            val = getattr(solicitud, campo, None)
            if not val or (isinstance(val, str) and not val.strip()):
                faltantes.append(campo)
        if not solicitud.stack_declarado:
            faltantes.append("stack_declarado")
        return faltantes
