# Feature Specification: Registro Arquitectónico de Aplicaciones y Tecnologías

**Feature Branch**: `001-registro-arquitectonico`
**Created**: 2026-05-06
**Status**: Draft
**Input**: MVP del agente ROBOK — flujo de registro arquitectónico con cuatro roles (Intake, Validador, Aprobador humano, Ejecutor)

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Solicitante completa un registro exitoso (Priority: P1)

Un desarrollador o equipo necesita un ID de aplicación o tecnología para crear un repositorio, marcar infraestructura o configurar observabilidad. Hoy ese trámite existe pero tiene fricciones: solicitudes mal completadas, naming inconsistente, falta de validación al momento del registro, retrabajo posterior.

Con ROBOK, el solicitante inicia la solicitud por un canal definido (chat o formulario estructurado). El agente conduce un flujo para completar y normalizar la información. La solicitud pasa por validación arquitectónica automática, se genera una propuesta estructurada, un miembro del equipo de arquitectura la aprueba, y el registro se ejecuta. El solicitante recibe su ID con trazabilidad completa del proceso.

**Why this priority**: Es el flujo principal y la única razón de existir del MVP. Sin este path funcionando end-to-end no hay MVP.

**Independent Test**: Puede testarse completamente enviando una solicitud real de registro para una aplicación de prueba y verificando que el ID quede registrado en el sistema correspondiente, con trazabilidad auditable de cada paso.

**Acceptance Scenarios**:

1. **Given** un solicitante inicia una solicitud con información incompleta, **When** el agente conduce el flujo de intake, **Then** el agente identifica los campos faltantes, los solicita uno a uno, y produce una solicitud normalizada y completa antes de continuar.

2. **Given** una solicitud normalizada y completa, **When** el validador arquitectónico la analiza, **Then** el agente verifica que no exista un ID duplicado con nombre similar, que el stack declarado esté aprobado por arquitectura, que haya un dueño técnico identificado, y que el naming siga las convenciones vigentes.

3. **Given** una solicitud válida sin alertas arquitectónicas, **When** el agente genera la propuesta, **Then** el equipo de arquitectura recibe una propuesta estructurada con todos los campos normalizados, las validaciones realizadas y su resultado, y una acción clara: aprobar, modificar o rechazar.

4. **Given** una propuesta aprobada por el arquitecto, **When** el ejecutor procesa el registro, **Then** el ID queda creado en el sistema de registro, disponible para consumo por los sistemas downstream (repos, infra, observabilidad), y toda la trazabilidad del flujo queda registrada.

---

### User Story 2 — Arquitecto revisa y decide sobre una propuesta (Priority: P1)

Un miembro del equipo de arquitectura recibe una propuesta generada por el agente. Puede verla completa: la solicitud original normalizada, los resultados de la validación arquitectónica (incluyendo alertas o inconsistencias encontradas), y la propuesta de registro con el naming sugerido. Toma su decisión: aprobar, pedir modificaciones o rechazar.

**Why this priority**: El gate humano es parte del diseño del MVP, no un detalle secundario. El arquitecto debe poder ejercer su rol de forma informada y eficiente.

**Independent Test**: Se puede testear presentando al arquitecto una propuesta pre-generada (con alertas y sin alertas) y verificando que las tres acciones posibles (aprobar / modificar / rechazar) funcionan y quedan trazadas.

**Acceptance Scenarios**:

1. **Given** una propuesta llega al arquitecto, **When** la revisa, **Then** puede ver: solicitud original, campos normalizados, resultado de cada validación, alertas si las hay, y la propuesta de naming/registro resultante — todo en un solo lugar, sin tener que buscar contexto adicional.

2. **Given** el arquitecto decide aprobar, **When** confirma la aprobación, **Then** el flujo avanza automáticamente a la ejecución del registro y la decisión queda registrada con timestamp e identidad del aprobador.

3. **Given** el arquitecto detecta un problema y pide modificaciones, **When** indica los cambios requeridos, **Then** la solicitud vuelve al solicitante con las observaciones claras, y el flujo puede retomarse sin perder el historial anterior.

4. **Given** el arquitecto rechaza la solicitud, **When** registra el motivo, **Then** el solicitante recibe la notificación con el motivo del rechazo y el flujo se cierra con trazabilidad completa.

---

### User Story 3 — Arquitecto revisa el historial de solicitudes (Priority: P2)

Un miembro del equipo de arquitectura quiere revisar solicitudes previas: qué se registró, quién lo solicitó, qué validaciones se corrieron, quién aprobó, qué alertas se ignoraron y por qué. Esto permite auditoría, aprendizaje y detección de patrones problemáticos.

**Why this priority**: La trazabilidad es un principio fundacional del MVP. Sin consulta del historial, la trazabilidad existe solo en los logs pero no es accionable para el equipo.

**Independent Test**: Puede testarse recuperando el historial completo de una solicitud ya procesada (exitosa o rechazada) y verificando que todos los pasos, decisiones y actores estén registrados y sean legibles.

**Acceptance Scenarios**:

1. **Given** una solicitud fue procesada (aprobada o rechazada), **When** un arquitecto consulta su historial, **Then** puede ver todos los pasos del flujo: intake, validaciones corridas y su resultado, propuesta generada, decisión del aprobador con motivo y timestamp, y resultado final.

2. **Given** el arquitecto quiere ver el historial de los últimos N registros, **When** consulta el listado, **Then** obtiene un resumen ordenado cronológicamente con estado de cada solicitud (en curso, aprobada, rechazada) y puede navegar al detalle de cada una.

---

### User Story 4 — Solicitud con alertas arquitectónicas (Priority: P2)

El validador detecta problemas en la solicitud: posible duplicación con un ID existente, stack no aprobado por arquitectura, o falta de dueño técnico. El flujo no se detiene automáticamente, sino que eleva las alertas al arquitecto aprobador para que tome la decisión con información completa.

**Why this priority**: Este escenario es el que más valor le agrega a arquitectura — hoy esas decisiones se toman sin acompañamiento. El agente los hace visibles y trazados.

**Independent Test**: Puede testarse enviando una solicitud que deliberadamente tenga nombre similar a uno existente y verificando que la alerta llega al arquitecto con el ID potencialmente duplicado identificado.

**Acceptance Scenarios**:

1. **Given** una solicitud con un nombre similar a un ID ya registrado, **When** el validador la analiza, **Then** la propuesta llega al arquitecto marcando la posible duplicación, con el ID similar identificado y la diferencia explicada, para que el arquitecto decida si procede.

2. **Given** una solicitud con un stack no aprobado por arquitectura, **When** el validador la analiza, **Then** la propuesta llega con la alerta de stack no aprobado y el arquitecto puede aprobar como excepción (documentada) o rechazar.

---

### Edge Cases

- ¿Qué pasa si el solicitante abandona el flujo de intake a mitad? La solicitud queda en estado "borrador" sin avanzar; puede retomarse o expira después de un período definido.
- ¿Qué pasa si el sistema de registro downstream está caído cuando el ejecutor intenta registrar? El ejecutor reporta el error, el estado queda como "pendiente de ejecución", y puede reintentarse sin repetir el flujo de aprobación.
- ¿Qué pasa si hay dos solicitudes simultáneas para nombres muy similares? El validador detecta la colisión potencial y las eleva al arquitecto con contexto de ambas.
- ¿Qué pasa si el arquitecto aprobador no responde en un plazo razonable? La solicitud permanece en estado "pendiente de aprobación" sin avanzar; el sistema puede emitir un recordatorio pero no toma decisiones autónomas.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema DEBE recibir solicitudes de registro a través de un canal de entrada definido (interfaz conversacional o formulario estructurado).
- **FR-002**: El sistema DEBE completar la información faltante de una solicitud mediante un flujo interactivo con el solicitante antes de pasar a validación.
- **FR-003**: El sistema DEBE normalizar los campos de la solicitud (nombre, tipo, dueño técnico, stack declarado) siguiendo las convenciones de nomenclatura de arquitectura.
- **FR-004**: El sistema DEBE validar cada solicitud contra los registros existentes para detectar posibles duplicaciones por nombre o funcionalidad similar.
- **FR-005**: El sistema DEBE validar que el stack tecnológico declarado esté en la lista de stacks aprobados por la gerencia de arquitectura.
- **FR-006**: El sistema DEBE validar que la solicitud tenga un dueño técnico identificado.
- **FR-007**: El sistema DEBE generar una propuesta estructurada que incluya: solicitud normalizada, resultado de cada validación, alertas si las hay, y naming propuesto para el registro.
- **FR-008**: El sistema DEBE presentar la propuesta a un miembro del equipo de arquitectura para su aprobación, modificación o rechazo antes de ejecutar el registro.
- **FR-009**: El sistema NO DEBE ejecutar el registro sin aprobación humana explícita.
- **FR-010**: El sistema DEBE permitir al arquitecto aprobar, solicitar modificaciones o rechazar una propuesta, con campo de observaciones en todos los casos.
- **FR-011**: El sistema DEBE ejecutar el registro en el sistema correspondiente una vez que la propuesta esté aprobada.
- **FR-012**: El sistema DEBE registrar trazabilidad completa de cada paso del flujo: intake, validaciones, propuesta generada, decisión del aprobador (con identidad y timestamp), y resultado de ejecución.
- **FR-013**: El sistema DEBE permitir consultar el historial completo de cualquier solicitud procesada.
- **FR-014**: El sistema DEBE mantener el estado de cada solicitud en curso (borrador, en validación, pendiente de aprobación, ejecutando, completada, rechazada).

### Key Entities

- **Solicitud de registro**: Representa el trámite iniciado por un solicitante. Tiene estado, historial de pasos y resultado final. Contiene la información del objeto a registrar (nombre, tipo, dueño, stack, propósito).
- **Propuesta arquitectónica**: Versión validada y estructurada de la solicitud, con el resultado de cada validación y el naming propuesto. Es el insumo que recibe el arquitecto aprobador.
- **Decisión de aprobación**: Registro de la acción del arquitecto (aprobar / modificar / rechazar), con identidad, timestamp y observaciones.
- **Registro ejecutado**: El ID resultante, creado en el sistema de registro downstream, con referencia a la solicitud que lo originó.
- **Evento de traza**: Registro inmutable de cada acción del flujo: quién hizo qué, cuándo, con qué input y qué resultado.
- **Criterios de arquitectura**: Conjunto de reglas y listas (stacks aprobados, convenciones de naming, etc.) que el validador aplica. Deben poder actualizarse sin redeployar el agente.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El flujo completo de registro — desde que el solicitante inicia hasta que el ID queda disponible — puede ejecutarse end-to-end sin intervención técnica externa al flujo diseñado.
- **SC-002**: El tiempo promedio del flujo de registro, desde la solicitud hasta el ID disponible, mejora de forma medible respecto al proceso actual (línea base a definir antes de lanzar el MVP).
- **SC-003**: El 100% de los registros ejecutados tiene trazabilidad completa auditable: se puede reconstruir todo el flujo de cada solicitud a partir de los logs.
- **SC-004**: La proporción de propuestas que el arquitecto aprueba sin modificaciones mejora con el tiempo, indicando que el validador y el intake están calibrando bien.
- **SC-005**: El equipo de arquitectura prefiere usar el agente en lugar del proceso actual para registros nuevos — medido por adopción voluntaria al final del período de piloto.
- **SC-006**: Ningún ID es registrado sin aprobación humana explícita documentada — verificable al 100% en el historial de trazas.

---

## Assumptions

- El sistema de registro actual (donde viven los IDs de aplicaciones y tecnologías) tiene una interfaz programática (API, CLI, o base de datos accesible) que el ejecutor puede invocar.
- Los criterios de validación arquitectónica (stacks aprobados, convenciones de naming, etc.) pueden expresarse como configuración estructurada legible por el agente.
- El equipo de arquitectura tiene acceso a un canal de notificación (email, Slack, u otro) para recibir propuestas y actuar sobre ellas.
- El canal de entrada inicial (donde el solicitante inicia el trámite) se define durante la fase de planificación técnica en función de lo que sea más práctico en el contexto actual.
- El MVP corre en un entorno controlado (no producción crítica); el blast radius de un error es reversible.
- La autenticación e identidad del aprobador se resuelve con el mecanismo disponible en el canal elegido; no se construye un sistema de identidad propio.
- Los sistemas downstream (repos, infra, observabilidad) siguen consumiendo el ID por sus propios medios, como hoy. La integración con ellos está fuera del alcance del MVP.
