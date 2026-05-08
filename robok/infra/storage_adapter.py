from __future__ import annotations
import json
import os
import uuid
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

import yaml
from sqlalchemy import create_engine, text, Engine

from robok.domain.models import (
    CriteriosArquitectura,
    Decision,
    EstadoSolicitud,
    EventoTraza,
    Propuesta,
    ResultadoValidacion,
    Solicitud,
)
from robok.domain.ports import StoragePort

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS solicitudes (
    id TEXT PRIMARY KEY,
    tipo TEXT,
    nombre_propuesto TEXT,
    proposito TEXT,
    stack_declarado TEXT,
    dueno_tecnico TEXT,
    solicitante TEXT NOT NULL,
    area_negocio TEXT,
    estado TEXT NOT NULL,
    id_registrado TEXT,
    canal_origen TEXT,
    creada_en TEXT NOT NULL,
    actualizada_en TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS propuestas (
    id TEXT PRIMARY KEY,
    solicitud_id TEXT NOT NULL REFERENCES solicitudes(id),
    nombre_normalizado TEXT,
    validaciones TEXT NOT NULL,
    generada_en TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS decisiones (
    id TEXT PRIMARY KEY,
    propuesta_id TEXT NOT NULL REFERENCES propuestas(id),
    accion TEXT NOT NULL,
    observaciones TEXT,
    arquitecto_id TEXT NOT NULL,
    tomada_en TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS eventos_traza (
    id TEXT PRIMARY KEY,
    solicitud_id TEXT NOT NULL REFERENCES solicitudes(id),
    rol TEXT NOT NULL,
    accion TEXT NOT NULL,
    payload TEXT NOT NULL,
    timestamp TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_eventos_solicitud ON eventos_traza(solicitud_id);
CREATE INDEX IF NOT EXISTS idx_solicitudes_estado ON solicitudes(estado);
"""


class SQLiteStorageAdapter(StoragePort):
    def __init__(self, database_url: str, criteria_dir: str):
        self._engine: Engine = create_engine(database_url)
        self._criteria_dir = Path(criteria_dir)
        self._init_schema()

    def _init_schema(self) -> None:
        with self._engine.connect() as conn:
            for stmt in SCHEMA_SQL.strip().split(";"):
                stmt = stmt.strip()
                if stmt:
                    conn.execute(text(stmt))
            # Migración: agregar id_registrado si no existe (bases existentes)
            try:
                conn.execute(text("ALTER TABLE solicitudes ADD COLUMN id_registrado TEXT"))
            except Exception:
                pass  # columna ya existe
            conn.commit()

    # --- Solicitudes ---

    def guardar_solicitud(self, solicitud: Solicitud) -> None:
        with self._engine.connect() as conn:
            existing = conn.execute(
                text("SELECT id FROM solicitudes WHERE id = :id"), {"id": solicitud.id}
            ).fetchone()
            if existing:
                conn.execute(
                    text("""
                        UPDATE solicitudes SET tipo=:tipo, nombre_propuesto=:nombre,
                        proposito=:proposito, stack_declarado=:stack, dueno_tecnico=:dueno,
                        area_negocio=:area, estado=:estado, id_registrado=:id_registrado,
                        actualizada_en=:updated
                        WHERE id=:id
                    """),
                    {
                        "tipo": solicitud.tipo,
                        "nombre": solicitud.nombre_propuesto,
                        "proposito": solicitud.proposito,
                        "stack": json.dumps(solicitud.stack_declarado),
                        "dueno": solicitud.dueno_tecnico,
                        "area": solicitud.area_negocio,
                        "estado": solicitud.estado.value,
                        "id_registrado": solicitud.id_registrado,
                        "updated": solicitud.actualizada_en.isoformat(),
                        "id": solicitud.id,
                    },
                )
            else:
                conn.execute(
                    text("""
                        INSERT INTO solicitudes
                        (id, tipo, nombre_propuesto, proposito, stack_declarado,
                         dueno_tecnico, solicitante, area_negocio, estado, id_registrado,
                         canal_origen, creada_en, actualizada_en)
                        VALUES (:id, :tipo, :nombre, :proposito, :stack, :dueno,
                                :solicitante, :area, :estado, :id_registrado, :canal, :created, :updated)
                    """),
                    {
                        "id": solicitud.id,
                        "tipo": solicitud.tipo,
                        "nombre": solicitud.nombre_propuesto,
                        "proposito": solicitud.proposito,
                        "stack": json.dumps(solicitud.stack_declarado),
                        "dueno": solicitud.dueno_tecnico,
                        "solicitante": solicitud.solicitante,
                        "area": solicitud.area_negocio,
                        "estado": solicitud.estado.value,
                        "id_registrado": solicitud.id_registrado,
                        "canal": solicitud.canal_origen,
                        "created": solicitud.creada_en.isoformat(),
                        "updated": solicitud.actualizada_en.isoformat(),
                    },
                )
            conn.commit()

    def obtener_solicitud(self, id: str) -> Solicitud:
        with self._engine.connect() as conn:
            row = conn.execute(
                text("SELECT * FROM solicitudes WHERE id = :id"), {"id": id}
            ).fetchone()
        if not row:
            raise KeyError(f"Solicitud no encontrada: {id}")
        return self._row_to_solicitud(row)

    def buscar_registros_similares(self, nombre: str, umbral: float = 0.6) -> list[str]:
        nombre_lower = nombre.lower()
        with self._engine.connect() as conn:
            rows = conn.execute(
                text("SELECT nombre_propuesto FROM solicitudes WHERE estado = 'completada'")
            ).fetchall()
        resultado = []
        for r in rows:
            candidato = (r.nombre_propuesto or "").lower()
            if not candidato:
                continue
            # Substring o similitud por SequenceMatcher
            ratio = SequenceMatcher(None, nombre_lower, candidato).ratio()
            if nombre_lower in candidato or candidato in nombre_lower or ratio >= umbral:
                resultado.append(r.nombre_propuesto)
        return resultado

    # --- Eventos ---

    def registrar_evento(self, evento: EventoTraza) -> None:
        with self._engine.connect() as conn:
            conn.execute(
                text("""
                    INSERT INTO eventos_traza (id, solicitud_id, rol, accion, payload, timestamp)
                    VALUES (:id, :solicitud_id, :rol, :accion, :payload, :ts)
                """),
                {
                    "id": evento.id,
                    "solicitud_id": evento.solicitud_id,
                    "rol": evento.rol,
                    "accion": evento.accion,
                    "payload": json.dumps(evento.payload),
                    "ts": evento.timestamp.isoformat(),
                },
            )
            conn.commit()

    # --- Historial ---

    def listar_borradores_de_solicitante(self, solicitante_id: str) -> list[Solicitud]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                text("SELECT * FROM solicitudes WHERE solicitante = :s AND estado = 'borrador' ORDER BY creada_en DESC"),
                {"s": solicitante_id},
            ).fetchall()
        return [self._row_to_solicitud(r) for r in rows]

    def listar_solicitudes(self, limite: int = 10, estado_filtro: str | None = None, solicitante_filtro: str | None = None) -> list[Solicitud]:
        query = "SELECT * FROM solicitudes"
        conditions = []
        params: dict = {}
        if estado_filtro:
            conditions.append("estado = :estado")
            params["estado"] = estado_filtro
        if solicitante_filtro:
            conditions.append("solicitante = :solicitante")
            params["solicitante"] = solicitante_filtro
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY creada_en DESC LIMIT :limite"
        params["limite"] = limite
        with self._engine.connect() as conn:
            rows = conn.execute(text(query), params).fetchall()
        return [self._row_to_solicitud(r) for r in rows]

    def obtener_historial_completo(self, solicitud_id: str) -> tuple[Solicitud, list[EventoTraza]]:
        solicitud = self.obtener_solicitud(solicitud_id)
        with self._engine.connect() as conn:
            rows = conn.execute(
                text("SELECT * FROM eventos_traza WHERE solicitud_id = :id ORDER BY timestamp ASC"),
                {"id": solicitud_id},
            ).fetchall()
        eventos = [
            EventoTraza(
                id=r.id,
                solicitud_id=r.solicitud_id,
                rol=r.rol,
                accion=r.accion,
                payload=json.loads(r.payload),
                timestamp=datetime.fromisoformat(r.timestamp),
            )
            for r in rows
        ]
        return solicitud, eventos

    def _row_to_solicitud(self, row) -> Solicitud:
        return Solicitud(
            id=row.id,
            tipo=row.tipo,
            nombre_propuesto=row.nombre_propuesto,
            proposito=row.proposito,
            stack_declarado=json.loads(row.stack_declarado or "[]"),
            dueno_tecnico=row.dueno_tecnico,
            solicitante=row.solicitante,
            area_negocio=row.area_negocio,
            estado=EstadoSolicitud(row.estado),
            id_registrado=getattr(row, "id_registrado", None),
            canal_origen=row.canal_origen,
            creada_en=datetime.fromisoformat(row.creada_en),
            actualizada_en=datetime.fromisoformat(row.actualizada_en),
        )

    # --- Criterios ---

    def obtener_criterios(self) -> CriteriosArquitectura:
        def load(filename: str) -> dict:
            path = self._criteria_dir / filename
            if not path.exists():
                return {}
            with open(path) as f:
                return yaml.safe_load(f) or {}

        stacks_data = load("stacks_aprobados.yaml")
        naming_data = load("convenciones_naming.yaml")
        dominios_data = load("dominios_negocio.yaml")

        # Flatten all stack lists from stacks_aprobados.yaml
        stacks: list[str] = []
        for v in stacks_data.values():
            if isinstance(v, list):
                stacks.extend(v)

        return CriteriosArquitectura(
            stacks_aprobados=stacks,
            prefijos_por_tipo=naming_data.get("prefijos_por_tipo", {"aplicacion": "APP", "tecnologia": "TECH"}),
            dominios_negocio=dominios_data.get("dominios", []),
            longitud_max_nombre=naming_data.get("longitud_max_nombre", 40),
            separador_naming=naming_data.get("separador", "-"),
        )
