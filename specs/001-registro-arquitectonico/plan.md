# Implementation Plan: Registro Arquitectónico de Apps y Tecnologías

**Branch**: `001-registro-arquitectonico` | **Date**: 2026-05-06
**Spec**: [spec.md](./spec.md)

---

## Summary

Construir el agente MVP de ROBOK para el flujo de registro arquitectónico. El agente recibe solicitudes via Slack, conduce el intake conversacional, valida contra criterios de arquitectura, presenta una propuesta estructurada al arquitecto aprobador (gate humano obligatorio), y ejecuta el registro en el sistema downstream una vez aprobado. Todo el flujo queda trazado de forma auditable.

Stack: Python 3.12, Anthropic SDK, Slack Bot (slack-bolt), SQLite + SQLAlchemy Core, criterios en YAML.
Patrón: Hexagonal Pragmático — `domain/` nunca importa de `infra/`.

---

## Technical Context

**Language/Version**: Python 3.12
**Primary Dependencies**: `anthropic`, `slack-bolt`, `sqlalchemy`, `pyyaml`, `python-dotenv`
**Storage**: SQLite (SQLAlchemy Core) — migrable a PostgreSQL cambiando solo `storage_adapter.py`
**Testing**: pytest — tests de dominio (mocks, sin credenciales) + tests de integración
**Target Platform**: Linux server / entorno local del equipo de arquitectura
**Project Type**: Bot de Slack con dominio de agente IA
**Performance Goals**: Respuesta del bot < 3 segundos en operaciones síncronas; el flujo completo puede tomar horas (espera de aprobación humana — asíncrono por diseño)
**Constraints**: Sin decisiones autónomas sin gate humano; trazabilidad 100% de cada paso
**Scale/Scope**: Decenas de solicitudes por mes en el MVP — SQLite es suficiente

---

## Constitution Check

| Principio | ¿Se respeta? | Evidencia |
|---|---|---|
| I. Dolor real | ✅ | El proceso de registro existe y tiene fricciones documentadas |
| II. Procesos con roles explícitos | ✅ | 4 roles modelados: Intake, Validador, Aprobador humano, Ejecutor |
| III. Humano en puntos críticos | ✅ | `FR-009`: El sistema NO ejecuta sin aprobación humana explícita |
| IV. Trazabilidad desde el inicio | ✅ | `EventoTraza` inmutable en cada paso; `StoragePort.registrar_evento()` obligatorio |
| V. Acoplamiento honesto | ✅ | Un adapter por port; sin adapters alternativos; ports definidos para testeo, no para fingir flexibilidad |
| VI. 12 meses, no 5 años | ✅ | Sin planner dinámico, policy engine, blackboard, evaluation engine ni capa de abstracción de LLM |
| VII. Visibilidad para líderes | ✅ | US3: historial auditable de solicitudes; `SC-003`: 100% de trazabilidad |

**Gate: PASADO.** No hay violaciones que justificar.

---

## Project Structure

### Documentation (this feature)

```text
specs/001-registro-arquitectonico/
├── spec.md           ✅ Creado
├── plan.md           ✅ Este archivo
├── research.md       ✅ Creado (Phase 0)
├── data-model.md     ✅ Creado (Phase 1)
├── quickstart.md     ✅ Creado (Phase 1)
├── contracts/
│   ├── slack-intake-flow.md      ✅ Creado
│   └── slack-approval-interface.md ✅ Creado
├── checklists/
│   └── requirements.md ✅ Creado
└── tasks.md          ⏳ Pendiente (/speckit-tasks)
```

### Source Code (repositorio raíz)

```text
robok/
├── domain/
│   ├── models.py              # Solicitud, Propuesta, Decisión, EventoTraza, CriteriosArquitectura
│   ├── ports.py               # LLMPort, StoragePort, NotificationPort, RegistrationSystemPort
│   ├── roles/
│   │   ├── intake.py          # Normaliza solicitud via LLMPort
│   │   ├── validator.py       # Valida contra CriteriosArquitectura
│   │   └── executor.py        # Ejecuta registro via RegistrationSystemPort
│   └── workflow.py            # Orquesta roles, maneja estados, inyección por parámetro
│
├── infra/
│   ├── llm_adapter.py             # LLMPort → Anthropic SDK
│   ├── storage_adapter.py         # StoragePort → SQLite + SQLAlchemy Core
│   ├── notification_adapter.py    # NotificationPort → slack-bolt
│   └── registration_adapter.py   # RegistrationSystemPort → Stub (→ API real)
│
├── criteria/
│   ├── stacks_aprobados.yaml
│   ├── convenciones_naming.yaml
│   └── dominios_negocio.yaml
│
├── tests/
│   ├── domain/          # Mocks de ports — sin credenciales, rápidos
│   └── integration/     # Infraestructura real — requieren .env
│
├── main.py              # Wires adapters → Workflow → Slack bot
├── pyproject.toml
├── .env.example
└── .env                 # gitignored
```

---

## Artifacts generados

| Archivo | Contenido |
|---|---|
| `research.md` | Stack final, decisiones de canal (Slack), storage (SQLite), criterios (YAML), adapter de registro (stub) |
| `data-model.md` | Entidades del dominio, máquina de estados de `Solicitud`, esquema SQL |
| `contracts/slack-intake-flow.md` | Flujo conversacional del Intake: campos, orden, manejo de interrupciones |
| `contracts/slack-approval-interface.md` | Interfaz de aprobación: mensaje Block Kit, acciones del arquitecto, notificaciones al solicitante |
| `quickstart.md` | Setup del proyecto, estructura de directorios, comandos para correr el bot |
