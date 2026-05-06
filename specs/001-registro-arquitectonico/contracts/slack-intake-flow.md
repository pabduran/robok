# Contrato: Flujo conversacional Intake (Slack)

**Tipo**: Conversación bot-usuario via Slack
**Actor**: Solicitante

---

## Inicio del flujo

El solicitante inicia mencionando al bot o enviándole un DM:

```
@robok quiero registrar una nueva aplicación
@robok necesito un ID de tecnología
```

El bot responde siempre confirmando el tipo de registro y solicitando el primer campo faltante.

---

## Secuencia de campos del Intake

El bot solicita los campos en este orden, uno por vez. Si el solicitante ya aportó alguno en el mensaje inicial, ese campo se omite.

| # | Campo | Pregunta del bot | Validación inmediata |
|---|---|---|---|
| 1 | `tipo` | "¿Qué querés registrar, una **aplicación** o una **tecnología**?" | Debe ser uno de los dos valores |
| 2 | `nombre_propuesto` | "¿Cómo se llamaría? (nombre corto, sin espacios, en inglés preferentemente)" | Longitud: 3-40 chars, sin espacios |
| 3 | `proposito` | "¿Para qué sirve? Describilo en una o dos oraciones." | No vacío |
| 4 | `stack_declarado` | "¿Qué tecnologías principales usará? (separadas por coma)" | Al menos una |
| 5 | `dueno_tecnico` | "¿Quién es el dueño técnico? (mencionalo con @)" | Usuario Slack válido |
| 6 | `area_negocio` | "¿A qué área de negocio pertenece?" | Opcional — si no sabe, el bot sugiere las áreas reconocidas |

---

## Estados del bot durante el Intake

- **Solicitando campo**: El bot hace una pregunta y espera respuesta.
- **Confirmando**: Luego de recibir todos los campos, el bot muestra un resumen y pide confirmación antes de avanzar.
- **Completado**: El bot confirma que la solicitud pasó a validación.

### Mensaje de confirmación (antes de avanzar a validación)

```
📋 *Resumen de tu solicitud:*

• Tipo: Aplicación
• Nombre: payments-gateway
• Propósito: Centraliza los pagos de todas las BUs
• Stack: Python, FastAPI, PostgreSQL
• Dueño técnico: @jsmith
• Área: Finanzas

¿Confirmás estos datos? (responde *sí* para continuar o *no* para corregir)
```

---

## Manejo de interrupciones

- Si el solicitante no responde en **48 horas**, la solicitud queda en estado `borrador`. El bot no insiste automáticamente.
- Si el solicitante escribe "cancelar" en cualquier momento, el flujo se cancela y la solicitud queda en `borrador`.
- El bot tolera correcciones: si el solicitante dice "cambiá el nombre a X", el bot actualiza el campo y continúa.

---

## Mensaje al completar el Intake

```
✅ Tu solicitud está en proceso de validación arquitectónica.
Te voy a avisar cuando tengamos una respuesta del equipo de arquitectura.

ID de seguimiento: SOL-20260506-001
```
