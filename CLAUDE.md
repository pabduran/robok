<!-- SPECKIT START -->
For additional context about technologies to be used, project structure,
shell commands, and other important information, read the current plan
<!-- SPECKIT END -->

# ROBOK

Iniciativa para incorporar agentes de IA al ciclo de desarrollo de software, comenzando por la gerencia de arquitectura.

## Documento guía

**`robok_vision_y_mvp_v1.md`** es la fuente de verdad y el spec de trabajo.
`robok_capacidades_fundacionales_v_0.md` y `Arquitectura desacoplada.md` describen la visión grande — son referencia, no plan de construcción.

## MVP en construcción

Agente para el **registro arquitectónico de aplicaciones y tecnologías**. Cuatro roles:
1. **Intake** — recibe y normaliza la solicitud
2. **Validador arquitectónico** — aplica criterios de la gerencia, detecta duplicaciones
3. **Aprobador humano** — gate crítico, no es un agente
4. **Ejecutor** — ejecuta el registro contra los sistemas correspondientes

## Principios de trabajo

- Construir sobre dolor real, no hipótesis
- Procesos modelados explícitamente con roles (no agentes monolíticos)
- Humano en los puntos críticos — los gates son parte del diseño
- Trazabilidad desde el inicio
- Acoplamiento honesto — elegir un stack y comprometerse; abstraer solo cuando un cambio real lo exija
- Diseñar para 12 meses, no para 5 años

## Spec-Driven Development

Este proyecto usa [spec-kit](https://github.com/github/spec-kit) v0.8.5.

Skills disponibles: `/speckit-constitution`, `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-implement`, `/speckit-analyze`, `/speckit-checklist`

Los artefactos de specs viven en `.specify/specs/NNN-nombre-feature/`.
La constitución del proyecto está en `.specify/memory/constitution.md`.
