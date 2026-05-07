# Flujo de Desarrollo Asistido por IA — ROBOK

**Fecha**: 2026-05-07  
**Contexto**: Cómo se trabaja en este proyecto usando Claude Code + Superpowers + Spec-Kit

---

## Qué es qué

El flujo combina tres capas de herramientas:

| Capa | Herramienta | Propósito |
|------|------------|-----------|
| **Motor de IA** | Claude Code (CLI) | Ejecuta todo. Es el intérprete que recibe los skills |
| **Superpowers** | Skills globales (`superpowers:*`) | Disciplina de proceso: cómo pensar, diseñar y verificar |
| **Spec-Kit** | Skills locales (`speckit-*`) | Ciclo de vida de features: spec → plan → tareas → código |

Los **skills de superpowers** definen el *cómo* (brainstorming antes de tocar código, verificar antes de declarar listo). Los **skills de speckit** definen el *qué* (los artefactos concretos que se producen para cada feature).

---

## Mapa de artefactos

```
robok/
├── docs/
│   ├── init/                          ← Visión inicial (escrita por el humano)
│   │   └── robok_vision_y_mvp_v1.md  ← Fuente de verdad del MVP
│   ├── architecture/                  ← Diagramas C4 y de secuencia
│   │   ├── c4-components.md
│   │   ├── c4-containers.md
│   │   └── sequence-*.md
│   └── superpowers/
│       └── specs/                     ← Design docs del brainstorming
│           └── YYYY-MM-DD-<tema>-design.md
│
├── .specify/                          ← Framework spec-kit (config + templates)
│   ├── memory/
│   │   └── constitution.md           ← Principios del proyecto (guardrail central)
│   └── templates/                    ← Plantillas para spec, plan, tasks
│
└── specs/                            ← Artefactos por feature
    └── NNN-nombre-feature/
        ├── spec.md                   ← User stories + criterios de aceptación
        ├── plan.md                   ← Plan técnico + constitution check
        ├── tasks.md                  ← Tareas ordenadas por dependencia
        ├── data-model.md             ← Modelo de datos (si aplica)
        ├── research.md               ← Investigación técnica
        ├── contracts/                ← Interfaces entre componentes
        └── checklists/               ← Checklists de requirements
```

---

## Flujo completo — vista general

```mermaid
flowchart TD
    A([💡 Idea / Dolor real]) --> B[Brainstorming\nsuperpowers:brainstorming]
    B --> C{¿Decisión\narquitectónica?}
    C -- Sí --> D[Design Doc\ndocs/superpowers/specs/]
    C -- No, es feature --> E[speckit-specify\nspecs/NNN-*/spec.md]
    D --> E
    E --> F[speckit-clarify\nRefinar spec con preguntas]
    F --> G{¿Spec OK?}
    G -- Revisar --> F
    G -- Aprobado --> H[speckit-plan\nspecs/NNN-*/plan.md]
    H --> I{Constitution\nCheck ✅}
    I -- Conflicto --> J[Ajustar diseño]
    J --> H
    I -- OK --> K[speckit-tasks\nspecs/NNN-*/tasks.md]
    K --> L[speckit-implement\nEjecutar tareas]
    L --> M[verification-before-completion\nVerificar antes de declarar listo]
    M --> N[Commit + PR]
    N --> O([Siguiente feature])

    style A fill:#f0f4ff,stroke:#4a6cf7
    style D fill:#fff3e0,stroke:#ff9800
    style E fill:#e8f5e9,stroke:#4caf50
    style H fill:#e8f5e9,stroke:#4caf50
    style K fill:#e8f5e9,stroke:#4caf50
    style L fill:#e8f5e9,stroke:#4caf50
    style N fill:#fce4ec,stroke:#e91e63
```

---

## Fase 0 — Fundación del proyecto (una sola vez)

```mermaid
sequenceDiagram
    actor H as Humano
    participant CC as Claude Code
    participant SK as Spec-Kit

    H->>CC: Documentos de visión iniciales
    Note over CC: docs/init/robok_vision_y_mvp_v1.md
    H->>CC: /speckit-constitution
    CC->>SK: Lee vision + principios
    SK-->>CC: constitution.md
    Note over SK: .specify/memory/constitution.md
    H->>CC: /brainstorming (decisiones arquitectónicas)
    CC-->>H: Design docs de arquitectura
    Note over CC: docs/superpowers/specs/YYYY-MM-DD-*-design.md
    H->>H: Revisa y aprueba
```

La **constitución** captura los principios de trabajo del proyecto (construir sobre dolor real, humano en los gates, sin abstracciones prematuras). Es el guardrail que todo plan debe respetar — y se verifica explícitamente en cada `plan.md`.

---

## Fase 1 — Diseño de feature (Brainstorming)

```mermaid
sequenceDiagram
    actor H as Humano
    participant CC as Claude Code

    H->>CC: Describe la feature (puede ser vaga)
    CC->>CC: superpowers:brainstorming
    CC->>CC: Explora contexto del proyecto
    CC-->>H: Pregunta 1 (una a la vez)
    H-->>CC: Responde
    CC-->>H: Pregunta 2
    H-->>CC: Responde
    CC-->>H: Propone 2-3 enfoques con trade-offs
    H-->>CC: Elige enfoque
    CC-->>H: Presenta diseño por secciones
    H-->>CC: Aprueba o pide ajustes
    CC->>CC: Escribe design doc
    Note over CC: docs/superpowers/specs/YYYY-MM-DD-topic-design.md
    CC->>CC: Hace commit
    H->>H: Revisa design doc final
```

**Output**: Un design doc en `docs/superpowers/specs/` que captura el *por qué* y el *qué* antes de tocar código.

---

## Fase 2 — Especificación (Spec-Kit)

```mermaid
sequenceDiagram
    actor H as Humano
    participant CC as Claude Code
    participant SK as Spec-Kit

    H->>CC: /speckit-specify <descripción>
    CC->>SK: speckit-specify skill
    SK-->>CC: spec.md con user stories + criterios
    Note over SK: specs/NNN-nombre-feature/spec.md
    CC-->>H: Spec generada
    H->>CC: /speckit-clarify
    CC->>SK: speckit-clarify skill
    SK-->>H: Hasta 5 preguntas de clarificación
    H-->>CC: Respuestas
    CC->>SK: Encode respuestas en spec.md
    CC-->>H: Spec actualizada
    H->>H: 🔴 GATE: Revisar y aprobar spec
```

**Output**: `specs/NNN-*/spec.md` con user stories priorizadas, cada una con escenarios de aceptación independientemente testeables.

---

## Fase 3 — Plan e implementación (Spec-Kit)

```mermaid
sequenceDiagram
    actor H as Humano
    participant CC as Claude Code
    participant SK as Spec-Kit

    H->>CC: /speckit-plan
    CC->>SK: Lee spec.md + constitution.md
    SK-->>CC: plan.md con constitution check
    Note over SK: specs/NNN-*/plan.md
    CC-->>H: Plan técnico

    H->>CC: /speckit-tasks
    CC->>SK: Lee plan.md
    SK-->>CC: tasks.md ordenado por dependencias
    Note over SK: specs/NNN-*/tasks.md
    CC-->>H: Lista de tareas [P] paralelas / secuenciales

    H->>H: 🔴 GATE: Revisar plan y tareas

    H->>CC: /speckit-implement
    CC->>SK: Procesa tasks.md una por una
    loop Por cada tarea
        SK-->>CC: Ejecuta tarea
        CC->>CC: Marca tarea [x] completada
    end
    CC->>CC: verification-before-completion
    CC->>CC: Commit
    CC-->>H: Feature lista
```

**Anotaciones en tasks.md**:
- `[P]` — puede correr en paralelo (archivos distintos, sin dependencias)
- Sin `[P]` — secuencial, espera a la anterior

---

## Ciclo por feature — resumen compacto

```mermaid
stateDiagram-v2
    [*] --> Idea
    Idea --> Diseño: /brainstorming
    Diseño --> Spec: /speckit-specify
    Spec --> Spec: /speckit-clarify
    Spec --> GateSpec: Humano revisa
    GateSpec --> Spec: Cambios
    GateSpec --> Plan: Aprobado
    Plan --> Tasks: /speckit-plan → /speckit-tasks
    Tasks --> GatePlan: Humano revisa
    GatePlan --> Plan: Ajustes
    GatePlan --> Código: Aprobado
    Código --> Código: /speckit-implement
    Código --> Verificación: verification-before-completion
    Verificación --> Commit: ✅ Todo OK
    Commit --> [*]
```

---

## Skills disponibles — referencia rápida

### Superpowers (globales, aplican a cualquier proyecto)

| Skill | Cuándo usarlo |
|-------|--------------|
| `superpowers:brainstorming` | Antes de cualquier feature o decisión arquitectónica |
| `superpowers:writing-plans` | Cuando hay spec lista y hay que planificar implementación |
| `superpowers:verification-before-completion` | Antes de declarar que algo está listo |
| `superpowers:finishing-a-development-branch` | Al cerrar una rama (merge, PR, limpieza) |
| `superpowers:systematic-debugging` | Ante cualquier bug o fallo inesperado |
| `superpowers:test-driven-development` | Al implementar cualquier feature o bugfix |

### Spec-Kit (locales, en `.claude/skills/speckit-*`)

| Skill | Qué produce | Dónde |
|-------|------------|-------|
| `/speckit-constitution` | Principios del proyecto | `.specify/memory/constitution.md` |
| `/speckit-specify` | Feature spec con user stories | `specs/NNN-*/spec.md` |
| `/speckit-clarify` | Preguntas para refinar spec | Actualiza `spec.md` |
| `/speckit-plan` | Plan técnico con constitution check | `specs/NNN-*/plan.md` |
| `/speckit-tasks` | Tareas ordenadas y anotadas | `specs/NNN-*/tasks.md` |
| `/speckit-implement` | Ejecución de tareas | Código |
| `/speckit-analyze` | Análisis de consistencia entre artefactos | Report inline |
| `/speckit-checklist` | Checklist personalizado | `specs/NNN-*/checklists/` |

---

## La constitución como guardrail central

```mermaid
graph LR
    C[constitution.md] --> B[Brainstorming\ndesign doc]
    C --> P[plan.md\nConstitution Check]
    C --> I[speckit-implement\nbehavior]
    
    B -.->|verifica contra| C
    P -.->|tabla explícita\n✅ / ❌| C
    I -.->|pattern central| C

    style C fill:#fff3e0,stroke:#ff9800,stroke-width:2px
```

Cada `plan.md` incluye una tabla de **Constitution Check** que verifica explícitamente cada principio:

| Principio | ¿Se respeta? | Evidencia |
|-----------|-------------|-----------|
| I. Dolor real | ✅/❌ | Descripción |
| II. Roles explícitos | ✅/❌ | Descripción |
| III. Humano en gates | ✅/❌ | Descripción |
| IV. Trazabilidad | ✅/❌ | Descripción |
| V. Acoplamiento honesto | ✅/❌ | Descripción |
| VI. 12 meses, no 5 años | ✅/❌ | Descripción |

---

## Historia del proyecto — cómo se construyó

```mermaid
timeline
    title ROBOK — Línea de tiempo de desarrollo

    2026-05-05 : ROBOK first commit
               : Setup inicial del repositorio

    2026-05-06 : /speckit-constitution
               : Constitución del proyecto ratificada
               : /brainstorming (arquitectura)
               : Design doc clean architecture
               : /speckit-specify (Feature 001)
               : spec.md registro arquitectónico
               : /speckit-plan + /speckit-tasks
               : plan.md + tasks.md completos

    2026-05-07 : /speckit-implement
               : MVP completo US1-US4
               : Integración Slack + gate humano
               : Diagramas C4 y secuencias
               : /speckit-specify (Feature 002)
               : spec.md retomar solicitud borrador
```

---

## Por qué este flujo funciona

**El humano decide, la IA ejecuta.**  
Cada gate (revisión de spec, revisión de plan) es una parada intencional donde el humano verifica que la dirección es correcta antes de invertir tiempo en implementación. El costo de corrección a nivel de spec es mínimo; a nivel de código ya implementado es alto.

**Los artefactos son la memoria del proyecto.**  
`spec.md` captura el *qué y por qué*. `plan.md` captura el *cómo y con qué restricciones*. `tasks.md` es el contrato de implementación. Si en seis meses alguien (o una IA en una nueva sesión) necesita entender una decisión, los artefactos están ahí.

**La constitución evita la sobreingeniería.**  
El "Constitution Check" en cada plan.md no es burocracia — es la pregunta "¿realmente necesitamos esto?". Si la respuesta activa el principio V (acoplamiento honesto) o el VI (12 meses, no 5 años), hay que justificarlo o simplificarlo.
