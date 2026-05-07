# Feature Specification: Retomar Solicitud en Borrador

**Feature Branch**: `002-retomar-solicitud-borrador`
**Created**: 2026-05-07
**Status**: Draft
**Input**: El solicitante puede editar una solicitud existente en estado BORRADOR en lugar de crear una nueva desde cero cuando el arquitecto ha pedido modificaciones.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Solicitante retoma su solicitud desde el DM de notificación (Priority: P1)

Cuando el arquitecto pide modificaciones, el solicitante recibe un DM con el feedback. Hoy tiene que volver a hacer el trámite desde cero. Con esta feature, el DM incluye un botón "✏️ Editar ahora" que le lleva directamente al flujo de edición de su solicitud existente, con los campos pre-llenados y el feedback del arquitecto visible como guía. Al confirmar los cambios, el flujo de registro se reinicia sobre la misma solicitud.

**Why this priority**: Es el flujo principal del caso de uso. El punto de dolor ocurre exactamente aquí: el solicitante acaba de recibir el feedback y quiere actuar sobre él de inmediato.

**Independent Test**: Puede testarse procesando una solicitud hasta que el arquitecto pida modificaciones (estado BORRADOR), verificando que el DM de notificación incluye el botón de edición, que al usarlo se presentan los campos actuales con el feedback visible, y que al confirmar la solicitud vuelve a procesar el flujo completo bajo el mismo ID.

**Acceptance Scenarios**:

1. **Given** una solicitud en estado BORRADOR con feedback del arquitecto registrado, **When** el solicitante presiona "✏️ Editar ahora" en el DM, **Then** el sistema presenta los campos actuales de la solicitud junto con el feedback del arquitecto destacado como contexto, para que el solicitante pueda modificar lo que corresponde.

2. **Given** el solicitante está en el flujo de edición, **When** modifica uno o más campos y confirma, **Then** el sistema registra exactamente qué campos cambiaron (con el valor anterior y el nuevo), y reinicia el flujo completo de registro (intake → validación → aprobación) sobre la misma solicitud, preservando todo el historial previo.

3. **Given** el solicitante no modifica ningún campo y confirma igual, **When** el sistema recibe la confirmación, **Then** el flujo continúa con los datos existentes sin error — el solicitante puede optar por re-enviar sin cambios.

4. **Given** el solicitante presiona el botón pero la solicitud ya no está en BORRADOR (fue retomada por otro medio o el estado cambió), **When** el sistema recibe la solicitud de edición, **Then** informa al solicitante que la solicitud ya no está disponible para edición.

---

### User Story 2 — Solicitante busca y retoma un borrador via comando (Priority: P1)

Un solicitante quiere retomar una solicitud en borrador que recibió feedback hace un tiempo y no la editó inmediatamente. Ejecuta el comando `@robok editar` (o equivalente según el canal), el sistema lista sus solicitudes en estado BORRADOR, y puede elegir cuál retomar para editarla.

**Why this priority**: El botón en el DM sirve para la acción inmediata, pero el solicitante puede no haber actuado en el momento. El comando garantiza que siempre pueda encontrar sus borradores pendientes.

**Independent Test**: Puede testarse con un solicitante que tiene una o más solicitudes en BORRADOR, ejecutando el comando, verificando que solo aparecen sus propias solicitudes (no las de otros), y confirmando que al seleccionar una se presenta el flujo de edición con el feedback correspondiente.

**Acceptance Scenarios**:

1. **Given** un solicitante ejecuta el comando de edición, **When** el sistema responde, **Then** presenta la lista de solicitudes propias en estado BORRADOR, ordenadas cronológicamente (más reciente primero), cada una con su nombre, fecha y el feedback del arquitecto que motivó el borrador.

2. **Given** el solicitante selecciona una solicitud de la lista, **When** confirma la selección, **Then** el sistema presenta el flujo de edición idéntico al del User Story 1 (campos actuales + feedback visible).

3. **Given** el solicitante ejecuta el comando pero no tiene solicitudes en BORRADOR, **When** el sistema consulta, **Then** informa claramente que no hay solicitudes pendientes de edición.

4. **Given** un solicitante intenta editar una solicitud que pertenece a otro solicitante, **When** el sistema verifica la identidad, **Then** rechaza la operación y notifica que esa solicitud no le pertenece.

---

### Edge Cases

- ¿Qué pasa si el solicitante tiene múltiples borradores pendientes? El sistema los lista todos y el solicitante elige cuál retomar.
- ¿Qué pasa si el arquitecto pide modificaciones varias veces sobre la misma solicitud? Cada ciclo acumula trazas bajo el mismo `solicitud_id`; el feedback mostrado durante la edición corresponde al último ciclo.
- ¿Qué pasa si el solicitante abandona el flujo de edición a mitad? La solicitud permanece en BORRADOR sin cambios — la edición no es destructiva hasta que el solicitante confirma.
- ¿Puede el solicitante retomar una solicitud rechazada? No — solo solicitudes en estado BORRADOR son retomables. Las rechazadas son terminales.
- ¿Puede el solicitante corregir un borrador que nunca llegó al arquitecto? Sí — cualquier solicitud en BORRADOR es retomable, incluyendo las abandonadas durante intake antes de ser revisadas por el arquitecto.
- ¿Hay límite de veces que una solicitud puede ser retomada? No en el MVP — el ciclo modificar/retomar puede repetirse.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema DEBE permitir al solicitante acceder al flujo de edición de una solicitud en BORRADOR a través del DM de notificación (botón "✏️ Editar ahora") sin necesidad de iniciar una nueva solicitud.
- **FR-002**: El sistema DEBE permitir al solicitante listar todas sus solicitudes en estado BORRADOR mediante un comando explícito en el canal, independientemente de si tienen o no feedback del arquitecto.
- **FR-003**: El sistema DEBE presentar los campos actuales de la solicitud durante el flujo de edición. Si existe feedback del arquitecto, debe mostrarse como contexto destacado; si no existe (borrador abandonado en intake), se indica "Sin observaciones del arquitecto".
- **FR-004**: El sistema DEBE permitir al solicitante modificar cualquier campo de la solicitud durante la edición.
- **FR-005**: El sistema DEBE registrar, con trazabilidad auditable, exactamente qué campos fueron modificados, con el valor anterior y el nuevo, bajo el mismo `solicitud_id` de la solicitud original.
- **FR-006**: El sistema DEBE reiniciar el flujo completo de registro (intake → validación → aprobación → ejecución) sobre la solicitud editada, sin crear una solicitud nueva.
- **FR-007**: El sistema DEBE verificar que el solicitante que intenta editar es el mismo que creó la solicitud, rechazando la operación si no coincide. En CLI, el `solicitante_id` se recibe como argumento explícito; en Slack, proviene del evento de plataforma.
- **FR-008**: El sistema DEBE verificar que la solicitud está en estado BORRADOR antes de permitir la edición, informando al solicitante si ya no es editable.
- **FR-009**: El sistema DEBE permitir al solicitante re-enviar su solicitud sin modificar ningún campo, continuando el flujo normalmente.
- **FR-010**: El sistema DEBE mostrar en el listado de borradores: nombre de la solicitud (si existe), fecha de creación, y el feedback del arquitecto si lo hay — o "Sin observaciones del arquitecto" si el borrador no pasó por un ciclo de modificación.

### Key Entities

- **Solicitud en borrador editable**: Una `Solicitud` en estado `BORRADOR` que tiene al menos un evento de traza con `accion="decision_modificar"`. Es el objeto central que el solicitante retoma y edita.
- **Feedback del arquitecto**: El contenido del campo `observaciones` del último `EventoTraza(rol="aprobador", accion="decision_modificar")` asociado a la solicitud. Se usa como contexto guía durante la edición.
- **Registro de edición**: Un `EventoTraza(rol="editor")` que documenta qué campos cambiaron (antes y después) al confirmar la edición. Garantiza la trazabilidad completa del ciclo de modificación.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El solicitante puede acceder al flujo de edición de su solicitud en borrador en menos de 2 pasos desde el DM de notificación (botón → editar → confirmar).
- **SC-002**: El 100% de las solicitudes retomadas y re-procesadas conserva la trazabilidad completa del ciclo anterior bajo el mismo identificador de solicitud — verificable en el historial.
- **SC-003**: El solicitante no necesita re-ingresar información que ya había proporcionado en el ciclo anterior; todos los campos previos están pre-llenados al iniciar la edición.
- **SC-004**: Ninguna edición de solicitud es posible por un solicitante diferente al creador original — verificable al 100% en las trazas de intento de acceso.
- **SC-005**: El listado de borradores muestra únicamente las solicitudes propias del solicitante que ejecuta el comando — sin fugas de información entre solicitantes.

---

## Clarifications

### Session 2026-05-07

- Q: ¿Cómo se resuelve la identidad del solicitante en el contexto CLI para el check de ownership? → A: El CLI recibe el `solicitante_id` como argumento explícito (ej: `--solicitante pablo`); el sistema confía en ese valor sin verificación adicional. El CLI es solo para pruebas locales del equipo.
- Q: ¿El comando `@robok editar` muestra todos los borradores del solicitante o solo los que tienen feedback del arquitecto? → A: Muestra todos los borradores del solicitante en estado BORRADOR, incluyendo los abandonados durante intake. Para los que no tienen feedback del arquitecto, se muestra "Sin observaciones del arquitecto". Esto cubre el caso de un solicitante que quiere corregir datos incorrectos antes de que el arquitecto revise.

---

## Assumptions

- La identidad del solicitante (`solicitante_id`) se provee explícitamente como argumento en el CLI (canal de pruebas locales) y viene del evento de plataforma en Slack (canal de producción).
- El mensaje de notificación de modificación (DM) tiene la capacidad de incluir botones interactivos con la `solicitud_id` como dato adjunto (en Slack: Block Kit con action payload; en CLI: se usa el comando explícito como única entrada).
- El feedback del arquitecto relevante para mostrar durante la edición es siempre el del último ciclo de modificación (no se acumulan feedbacks de múltiples ciclos en la pantalla de edición).
- No se construye un sistema de sesiones o locks para la edición concurrente — si dos instancias del mismo solicitante intentan editar a la vez, el último en confirmar gana (el primero puede quedar con datos desactualizados).
- La expiración de borradores (cuánto tiempo una solicitud puede permanecer en BORRADOR sin ser retomada) está fuera del alcance de esta feature.
