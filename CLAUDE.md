<!-- SPECKIT START -->
For additional context about technologies to be used, project structure,
shell commands, and other important information, read the current plan:
`specs/002-retomar-solicitud-borrador/plan.md`
<!-- SPECKIT END -->cpython-3.14.5rc1-linux-x86_64-gnu

# ROBOK

Iniciativa para incorporar agentes de IA al ciclo de desarrollo de software, comenzando por la gerencia de arquitectura.

## Documento guía

**`docs/init/robok_vision_y_mvp_v1.md`** es la fuente de verdad y el spec de trabajo.
`docs/init/robok_capacidades_fundacionales_v_0.md` y `docs/init/Arquitectura desacoplada.md` describen la visión grande — son referencia, no plan de construcción.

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

## Arquitectura del código

Este proyecto usa **Hexagonal Pragmático** (Ports & Adapters simplificado).

Regla central: `domain/` nunca importa de `infra/`. Nunca.

- `domain/` — lógica de los 4 roles, modelos, ports (interfaces abstractas)
- `infra/` — adapters concretos (LLM, storage, notificaciones, sistema de registro)
- Un solo adapter por port en el MVP — sin intercambiabilidad prematura
- Trazabilidad obligatoria en cada paso del flujo

Doc completo: `docs/superpowers/specs/2026-05-06-clean-architecture-design.md`

## Desarrollo local

- Bot (dev): `./dev.sh >> /tmp/robok-bot.log 2>&1 &` — auto-restart al detectar cambios en `robok/` o `main.py`
- Bot (manual): `uv run python main.py` (Socket Mode, requiere `.env` con tokens)
- Logs: `tail -f /tmp/robok-bot.log | grep -v "Sending\|Received"` — filtra ruido HTTP de Bolt
- Restart bot (manual): `kill $(pgrep -f "python main.py")` luego `uv run python main.py >> /tmp/robok-bot.log 2>&1 &`
- Tests: `uv run pytest tests/ -q` — deben pasar antes de reiniciar el bot
- Debug Slack: `logging.basicConfig(level=logging.DEBUG)` en `main.py`

## Git

- Al hacer merge de un PR: **NO borrar la rama**. Usar `gh pr merge --squash` sin `--delete-branch`.

## Spec-Driven Development

⚠️  Antes de `/speckit-specify`: verificar que la rama actual NO es `main`. Si es `main`, crear rama primero.

Este proyecto usa [spec-kit](https://github.com/github/spec-kit) v0.8.5.

Skills disponibles: `/speckit-constitution`, `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-implement`, `/speckit-analyze`, `/speckit-checklist`

Los artefactos de specs viven en `.specify/specs/NNN-nombre-feature/`.
La constitución del proyecto está en `.specify/memory/constitution.md`.
