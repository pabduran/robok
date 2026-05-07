from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import uuid


class EstadoSolicitud(str, Enum):
    BORRADOR = "borrador"
    EN_VALIDACION = "en_validacion"
    PENDIENTE_APROBACION = "pendiente_aprobacion"
    EJECUTANDO = "ejecutando"
    COMPLETADA = "completada"
    RECHAZADA = "rechazada"


# Transiciones de estado válidas
TRANSICIONES_VALIDAS: dict[EstadoSolicitud, list[EstadoSolicitud]] = {
    EstadoSolicitud.BORRADOR: [EstadoSolicitud.EN_VALIDACION],
    EstadoSolicitud.EN_VALIDACION: [EstadoSolicitud.PENDIENTE_APROBACION],
    EstadoSolicitud.PENDIENTE_APROBACION: [
        EstadoSolicitud.EJECUTANDO,
        EstadoSolicitud.BORRADOR,
        EstadoSolicitud.RECHAZADA,
    ],
    EstadoSolicitud.EJECUTANDO: [EstadoSolicitud.COMPLETADA, EstadoSolicitud.RECHAZADA],
    EstadoSolicitud.COMPLETADA: [],
    EstadoSolicitud.RECHAZADA: [],
}


@dataclass
class Solicitud:
    solicitante: str
    canal_origen: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    tipo: Optional[str] = None  # "aplicacion" | "tecnologia"
    nombre_propuesto: Optional[str] = None
    proposito: Optional[str] = None
    stack_declarado: list[str] = field(default_factory=list)
    dueno_tecnico: Optional[str] = None
    area_negocio: Optional[str] = None
    estado: EstadoSolicitud = EstadoSolicitud.BORRADOR
    id_registrado: Optional[str] = None
    creada_en: datetime = field(default_factory=datetime.utcnow)
    actualizada_en: datetime = field(default_factory=datetime.utcnow)

    def transicionar_a(self, nuevo_estado: EstadoSolicitud) -> None:
        permitidos = TRANSICIONES_VALIDAS.get(self.estado, [])
        if nuevo_estado not in permitidos:
            raise ValueError(
                f"Transición inválida: {self.estado} → {nuevo_estado}. "
                f"Permitidos: {[e.value for e in permitidos]}"
            )
        self.estado = nuevo_estado
        self.actualizada_en = datetime.utcnow()

    def esta_completa(self) -> bool:
        campos = [self.tipo, self.nombre_propuesto, self.proposito, self.dueno_tecnico]
        return all(c is not None and str(c).strip() != "" for c in campos) and len(self.stack_declarado) > 0


@dataclass
class ResultadoValidacion:
    tipo: str  # "duplicado" | "stack" | "naming" | "dueno"
    paso: bool
    detalle: str
    ids_similares: list[str] = field(default_factory=list)


@dataclass
class Propuesta:
    solicitud_id: str
    nombre_normalizado: str
    validaciones: list[ResultadoValidacion]
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    generada_en: datetime = field(default_factory=datetime.utcnow)

    @property
    def alertas(self) -> list[str]:
        return [v.detalle for v in self.validaciones if not v.paso]

    @property
    def tiene_alertas(self) -> bool:
        return any(not v.paso for v in self.validaciones)


@dataclass
class Decision:
    propuesta_id: str
    accion: str  # "aprobar" | "modificar" | "rechazar"
    arquitecto_id: str
    observaciones: str = ""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    tomada_en: datetime = field(default_factory=datetime.utcnow)


@dataclass
class EventoTraza:
    solicitud_id: str
    rol: str  # "intake" | "validador" | "aprobador" | "ejecutor" | "sistema"
    accion: str
    payload: dict
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class CriteriosArquitectura:
    stacks_aprobados: list[str]
    prefijos_por_tipo: dict[str, str]
    dominios_negocio: list[str]
    longitud_max_nombre: int = 40
    separador_naming: str = "-"

    def stack_esta_aprobado(self, stack_item: str) -> bool:
        return stack_item.lower() in [s.lower() for s in self.stacks_aprobados]

    def normalizar_nombre(self, tipo: str, nombre: str) -> str:
        prefijo = self.prefijos_por_tipo.get(tipo, "ID")
        nombre_limpio = nombre.lower().replace(" ", self.separador_naming)
        return f"{prefijo}{self.separador_naming}{nombre_limpio}"
