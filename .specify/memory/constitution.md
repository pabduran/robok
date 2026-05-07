# ROBOK Constitution

## Core Principles

### I. Construir sobre dolor real, no sobre hipótesis
Cada capacidad que se agregue debe responder a un problema concreto que ya se está viviendo. No se construye para problemas que podríamos tener. Antes de cualquier nueva funcionalidad, identificar explícitamente el dolor real que la origina.

### II. Procesos modelados explícitamente con roles
Si un flujo tiene etapas y roles, se modelan como tales. No se meten responsabilidades en un agente monolítico que "se las arregle". El MVP modela cuatro roles: Intake, Validador arquitectónico, Aprobador humano, Ejecutor. Cada spec debe identificar sus roles explícitamente.

### III. Humano en los puntos críticos (NON-NEGOTIABLE)
Los gates humanos son parte del diseño, no excepciones ni adornos. Se empieza con muchos gates y se retiran solo cuando la confianza demostrada lo permite. Ningún agente toma decisiones de impacto sin aprobación humana explícita.

### IV. Trazabilidad desde el inicio
Cada decisión y acción de los agentes queda registrada de forma que se pueda revisar, auditar y aprender de ella. Logs estructurados por paso y decisión son requisito, no nice-to-have.

### V. Acoplamiento honesto — sin abstracciones prematuras
No se abstrae prematuramente ni se finge intercambiabilidad que no se va a ejercer. Se adopta un stack concreto, se usa, y se abstrae solo cuando un cambio real lo exige. Tres usos similares antes de generalizar. El MVP no tiene adapters intercambiables, planner dinámico, policy engine sofisticado ni blackboard model.

### VI. Diseñar para 12 meses, no para 5 años
El ecosistema de IA agentic cambia rápido. Se va a tener que rehacer cosas: asumirlo libera de sobreingeniería. No se construye hoy la arquitectura que se va a necesitar dentro de dos años. Las capacidades de la visión grande (kernel agnóstico, evaluation engine, diffing de traces, datasets de regresión) se evalúan solo cuando el dolor real las justifique.

### VII. Visibilidad para los líderes
Quien lidera el equipo debe poder ver qué hacen los agentes, no como reporte ejecutivo sino como herramienta de trabajo. La observabilidad del sistema es tan importante como su capacidad de ejecución.

## MVP Scope Constraints

El primer caso de uso de ROBOK es el **registro arquitectónico de aplicaciones y tecnologías**. Todo desarrollo se evalúa contra este scope.

**Dentro del alcance del MVP:**
- Recibir solicitudes de registro por un canal definido
- Flujo conversacional/estructurado para completar la información (Intake)
- Validación contra criterios de arquitectura definidos (Validador)
- Detección de duplicaciones en registros existentes
- Propuesta estructurada para revisión humana (Aprobador)
- Ejecución del registro una vez aprobado (Ejecutor)
- Trazabilidad completa de cada paso

**Fuera del alcance del MVP (explícito):**
- Creación de repositorios
- Provisionamiento de infraestructura
- Configuración de observabilidad
- Decisiones autónomas sin gate humano
- Reemplazo del sistema de registro actual en paralelo

Antes de incorporar cualquier capacidad que no esté en esta lista, documentar el dolor real que la justifica.

## Development Workflow

- Cada feature sigue el ciclo: `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`
- Specs se crean en branches dedicadas siguiendo la numeración secuencial del proyecto
- El gate humano en el flujo de desarrollo es la revisión del spec y plan antes de ejecutar implementación
- Definition of done del MVP: flujo end-to-end funcional, gate humano operativo, trazabilidad auditable, mejora medible del tiempo promedio vs proceso actual, adopción voluntaria del equipo de arquitectura

## Governance

Esta constitución es el guardrail de todas las decisiones de diseño e implementación en ROBOK. Si una propuesta técnica contradice un principio aquí definido, el principio tiene precedencia. Las enmiendas requieren documentación explícita del motivo y actualización de este archivo.

**Version**: 1.0.0 | **Ratified**: 2026-05-06 | **Last Amended**: 2026-05-06
