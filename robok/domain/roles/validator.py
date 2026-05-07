from __future__ import annotations
from difflib import SequenceMatcher
from robok.domain.models import (
    EstadoSolicitud,
    EventoTraza,
    Propuesta,
    ResultadoValidacion,
    Solicitud,
)
from robok.domain.ports import StoragePort


def _stack_sugerido(invalido: str, aprobados: list[str]) -> str | None:
    mejor = max(aprobados, key=lambda s: SequenceMatcher(None, invalido, s).ratio(), default=None)
    if mejor and SequenceMatcher(None, invalido, mejor).ratio() >= 0.7:
        return mejor
    return None


class ValidatorRole:
    """Valida la solicitud contra criterios de arquitectura y genera una Propuesta."""

    def procesar(self, solicitud: Solicitud, storage: StoragePort) -> Propuesta:
        criterios = storage.obtener_criterios()
        validaciones: list[ResultadoValidacion] = []

        # 1. Duplicados
        similares = storage.buscar_registros_similares(solicitud.nombre_propuesto or "")
        validaciones.append(ResultadoValidacion(
            tipo="duplicado",
            paso=len(similares) == 0,
            detalle=(
                "Sin registros similares encontrados"
                if not similares
                else f"Posible duplicado con: {', '.join(similares)}"
            ),
            ids_similares=similares,
        ))

        # 2. Stack
        stacks_invalidos = [
            s for s in solicitud.stack_declarado
            if not criterios.stack_esta_aprobado(s)
        ]
        if stacks_invalidos:
            partes = []
            for s in stacks_invalidos:
                sugerencia = _stack_sugerido(s, criterios.stacks_aprobados)
                parte = s if not sugerencia else f"{s} (¿quisiste decir `{sugerencia}`?)"
                partes.append(parte)
            detalle_stack = f"Stacks no aprobados: {', '.join(partes)}"
        else:
            detalle_stack = "Todos los stacks aprobados"
        validaciones.append(ResultadoValidacion(
            tipo="stack",
            paso=len(stacks_invalidos) == 0,
            detalle=detalle_stack,
        ))

        # 3. Naming
        nombre = solicitud.nombre_propuesto or ""
        naming_ok = (
            len(nombre) >= 3
            and len(nombre) <= criterios.longitud_max_nombre
            and " " not in nombre
        )
        validaciones.append(ResultadoValidacion(
            tipo="naming",
            paso=naming_ok,
            detalle=(
                "Naming válido"
                if naming_ok
                else f"Nombre inválido: debe ser 3–{criterios.longitud_max_nombre} chars sin espacios"
            ),
        ))

        # 4. Dueño técnico
        dueno_ok = bool(solicitud.dueno_tecnico and solicitud.dueno_tecnico.strip())
        validaciones.append(ResultadoValidacion(
            tipo="dueno",
            paso=dueno_ok,
            detalle="Dueño técnico identificado" if dueno_ok else "Falta dueño técnico",
        ))

        nombre_normalizado = criterios.normalizar_nombre(
            solicitud.tipo or "aplicacion", solicitud.nombre_propuesto or ""
        )
        propuesta = Propuesta(
            solicitud_id=solicitud.id,
            nombre_normalizado=nombre_normalizado,
            validaciones=validaciones,
        )

        solicitud.transicionar_a(EstadoSolicitud.PENDIENTE_APROBACION)
        storage.guardar_solicitud(solicitud)
        storage.registrar_evento(EventoTraza(
            solicitud_id=solicitud.id,
            rol="validador",
            accion="propuesta_generada",
            payload={
                "nombre_normalizado": nombre_normalizado,
                "tiene_alertas": propuesta.tiene_alertas,
                "alertas": propuesta.alertas,
            },
        ))
        return propuesta
