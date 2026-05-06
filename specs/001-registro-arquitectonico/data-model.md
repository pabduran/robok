# Data Model: Registro Arquitectónico

**Branch**: `001-registro-arquitectonico` | **Date**: 2026-05-06

---

## Entidades del dominio (`domain/models.py`)

### `Solicitud`

El trámite principal. Tiene ciclo de vida completo con estado.

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | `str` (UUID) | Identificador único de la solicitud |
| `tipo` | `Literal["aplicacion", "tecnologia"]` | Qué se está registrando |
| `nombre_propuesto` | `str` | Nombre que propone el solicitante |
| `proposito` | `str` | Para qué sirve la app/tecnología |
| `stack_declarado` | `list[str]` | Tecnologías que usará |
| `dueno_tecnico` | `str` | Identificador del dueño técnico (usuario Slack o email) |
| `solicitante` | `str` | Quien hace la solicitud |
| `area_negocio` | `str` | Área o dominio de negocio |
| `estado` | `EstadoSolicitud` | Estado actual en el flujo |
| `canal_origen` | `str` | Canal de entrada (ej: `slack:C0123ABC`) |
| `creada_en` | `datetime` | Timestamp de creación |
| `actualizada_en` | `datetime` | Último cambio de estado |

### `EstadoSolicitud` (enum)

```
borrador
  ↓
en_validacion
  ↓
pendiente_aprobacion
  ↓
ejecutando
  ↓
completada
  └→ rechazada (desde pendiente_aprobacion o ejecutando si falla)
```

Transiciones válidas (el workflow las valida):

| Desde | Hacia | Trigger |
|---|---|---|
| `borrador` | `en_validacion` | Intake completa la normalización |
| `en_validacion` | `pendiente_aprobacion` | Validador genera la Propuesta |
| `pendiente_aprobacion` | `ejecutando` | Arquitecto aprueba |
| `pendiente_aprobacion` | `borrador` | Arquitecto pide modificaciones |
| `pendiente_aprobacion` | `rechazada` | Arquitecto rechaza |
| `ejecutando` | `completada` | Ejecutor registra el ID exitosamente |
| `ejecutando` | `rechazada` | Ejecutor falla (sistema downstream) |

---

### `Propuesta`

Resultado del Validador. Es lo que ve el arquitecto aprobador.

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | `str` (UUID) | Identificador único |
| `solicitud_id` | `str` | FK a Solicitud |
| `nombre_normalizado` | `str` | Naming sugerido siguiendo convenciones |
| `validaciones` | `list[ResultadoValidacion]` | Resultados de cada validación corrida |
| `alertas` | `list[str]` | Alertas que el arquitecto debe considerar |
| `tiene_alertas` | `bool` | Shortcut para filtrar propuestas con problemas |
| `generada_en` | `datetime` | Timestamp de generación |

### `ResultadoValidacion`

| Campo | Tipo | Descripción |
|---|---|---|
| `tipo` | `str` | Qué se validó (`"duplicado"`, `"stack"`, `"naming"`, `"dueno"`) |
| `paso` | `bool` | Si la validación pasó |
| `detalle` | `str` | Descripción del resultado |
| `ids_similares` | `list[str]` | Solo para tipo `"duplicado"` — IDs similares encontrados |

---

### `Decisión`

Acción del arquitecto aprobador. Inmutable una vez registrada.

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | `str` (UUID) | Identificador único |
| `propuesta_id` | `str` | FK a Propuesta |
| `accion` | `Literal["aprobar", "modificar", "rechazar"]` | La decisión tomada |
| `observaciones` | `str` | Texto libre del arquitecto |
| `arquitecto_id` | `str` | Identidad del arquitecto (Slack user ID) |
| `tomada_en` | `datetime` | Timestamp de la decisión |

---

### `EventoTraza`

Registro inmutable de cada acción del flujo. Nunca se modifica — solo se agrega.

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | `str` (UUID) | Identificador único |
| `solicitud_id` | `str` | FK a Solicitud |
| `rol` | `Literal["intake", "validador", "aprobador", "ejecutor", "sistema"]` | Quién generó el evento |
| `accion` | `str` | Qué se hizo (ej: `"solicitud_normalizada"`, `"alerta_duplicado"`) |
| `payload` | `dict` | Datos relevantes del evento (JSON) |
| `timestamp` | `datetime` | Cuándo ocurrió |

---

### `CriteriosArquitectura`

Conocimiento de negocio que usa el Validador. Su fuente es YAML en `criteria/`; el modelo es dominio.

| Campo | Tipo | Descripción |
|---|---|---|
| `stacks_aprobados` | `list[str]` | Tecnologías aceptadas por arquitectura |
| `prefijos_por_tipo` | `dict[str, str]` | Prefijos de naming por tipo (`{"aplicacion": "APP", "tecnologia": "TECH"}`) |
| `dominios_negocio` | `list[str]` | Áreas de negocio reconocidas |
| `longitud_max_nombre` | `int` | Límite de caracteres para el nombre del ID |
| `separador_naming` | `str` | Separador en el naming (`"-"` o `"_"`) |

---

## Esquema de Storage (SQLite)

Tres tablas, sin joins complejos. Cada entidad serializa su payload como JSON donde corresponde.

```sql
CREATE TABLE solicitudes (
    id TEXT PRIMARY KEY,
    tipo TEXT NOT NULL,
    nombre_propuesto TEXT,
    proposito TEXT,
    stack_declarado TEXT,      -- JSON array
    dueno_tecnico TEXT,
    solicitante TEXT NOT NULL,
    area_negocio TEXT,
    estado TEXT NOT NULL,
    canal_origen TEXT,
    creada_en TEXT NOT NULL,
    actualizada_en TEXT NOT NULL
);

CREATE TABLE propuestas (
    id TEXT PRIMARY KEY,
    solicitud_id TEXT NOT NULL REFERENCES solicitudes(id),
    nombre_normalizado TEXT,
    validaciones TEXT NOT NULL,  -- JSON array de ResultadoValidacion
    alertas TEXT NOT NULL,       -- JSON array
    tiene_alertas INTEGER NOT NULL,
    generada_en TEXT NOT NULL
);

CREATE TABLE decisiones (
    id TEXT PRIMARY KEY,
    propuesta_id TEXT NOT NULL REFERENCES propuestas(id),
    accion TEXT NOT NULL,
    observaciones TEXT,
    arquitecto_id TEXT NOT NULL,
    tomada_en TEXT NOT NULL
);

CREATE TABLE eventos_traza (
    id TEXT PRIMARY KEY,
    solicitud_id TEXT NOT NULL REFERENCES solicitudes(id),
    rol TEXT NOT NULL,
    accion TEXT NOT NULL,
    payload TEXT NOT NULL,   -- JSON
    timestamp TEXT NOT NULL
);

CREATE INDEX idx_eventos_solicitud ON eventos_traza(solicitud_id);
CREATE INDEX idx_solicitudes_estado ON solicitudes(estado);
```

Sin ORM complejo — SQLAlchemy Core (no ORM) es suficiente para este volumen.
