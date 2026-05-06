# ROBOK — Visión y primer paso

## Resumen ejecutivo

ROBOK es una iniciativa para incorporar agentes de IA al ciclo de desarrollo de software de la organización, comenzando por la gerencia de arquitectura. La visión a mediano plazo es contar con un equipo de agentes con roles definidos que colaboren en el desarrollo de cierto tipo de historias de usuario, con humanos validando puntos críticos del flujo y con visibilidad y control para los líderes de ingeniería. El primer paso concreto es un agente que automatice y mejore el proceso de registro de aplicaciones y tecnologías —un trámite arquitectónico que hoy ya existe en la organización y que es una puerta de entrada natural a otros procesos del ciclo de desarrollo.

Este documento separa intencionalmente dos planos: la **visión** que nos guía y el **MVP** que vamos a construir. La visión es ambiciosa y de varios años. El MVP es modesto, acotado y debe estar funcionando en un horizonte corto. La distancia entre ambos se cubre con disciplina: no construimos hoy la arquitectura que vamos a necesitar dentro de dos años.

---

## Parte 1 — La visión

### El problema que queremos resolver

El desarrollo de software en una organización mediana o grande pasa por un ciclo conocido: alguien identifica una necesidad, se diseña una solución, se registra y se aprueba, se implementa, se despliega, se opera y se mantiene. En cada una de esas etapas hay roles definidos —producto, arquitectura, desarrollo, QA, operaciones, seguridad— que aportan desde su perspectiva y traspasan el trabajo a la siguiente etapa.

Hoy una parte importante de ese trabajo es repetitivo, mecánico o sigue patrones reconocibles, especialmente para cierto tipo de historias de usuario donde la solución es estructuralmente conocida. Mucho del esfuerzo humano se gasta en tareas que no requieren juicio experto sino aplicación consistente de criterios y conocimiento ya existente en la organización.

Al mismo tiempo, los líderes de ingeniería y arquitectura tenemos un problema de visibilidad. No siempre sabemos qué se está construyendo, con qué criterios, con qué nivel de adherencia a los estándares, ni dónde se están repitiendo decisiones que ya se tomaron en otros equipos. El conocimiento arquitectónico de la organización está disperso y se pierde.

### La visión a mediano plazo

Queremos llegar a un modelo donde un equipo de agentes con roles especializados —análogos a los roles humanos del ciclo de desarrollo— pueda hacerse cargo de gran parte del trabajo en cierto tipo de historias de usuario, con humanos interviniendo solo en los puntos donde su juicio agrega valor real: validación de decisiones críticas, resolución de ambigüedad, aprobación de acciones de impacto y revisión de calidad.

En ese modelo, un líder de ingeniería como yo debería poder ver, en tiempo real, qué están haciendo los agentes, con qué criterios, con qué información de contexto, y poder intervenir cuando sea necesario. La visibilidad y el control son tan importantes como la capacidad de ejecución.

Eso implica varias cosas que nos importan desde el inicio, aunque no las construyamos todas el día uno:

- Los procesos deben estar **modelados explícitamente**, con etapas y roles identificados, no escondidos dentro de un agente monolítico.
- Las acciones de los agentes deben ser **trazables y auditables**: qué decidieron, con qué información, qué herramientas usaron.
- Los **humanos deben tener gates claros** en los puntos críticos, no como adorno sino como parte real del flujo.
- El conocimiento arquitectónico de la organización debe estar **disponible para los agentes** como contexto, no replicado ni inventado.

### Por qué empezar por arquitectura

Lidero hoy una gerencia de arquitectura, lo que significa que tengo acceso directo al usuario (yo mismo y mi equipo), autoridad para experimentar, y dolor real que conozco de primera mano. No necesito venderle la idea a nadie para empezar.

Además, arquitectura es una etapa del ciclo de desarrollo donde las decisiones tienen impacto duradero, donde la trazabilidad importa de verdad y donde la consistencia entre equipos es un problema real. Si logramos que un agente arquitectónico funcione bien y agregue valor, habremos validado las piezas más importantes de la visión: roles, gates humanos, trazabilidad y conocimiento organizacional como contexto.

Arquitectura no es el destino final. Es la puerta de entrada para construir, en pequeño y de forma segura, las capacidades que después extenderemos al resto del ciclo de desarrollo.

### Principios que nos vamos a dar

Estos principios aplican desde el primer día, aunque algunos se ejerzan plenamente recién más adelante:

- **Construir sobre dolor real, no sobre hipótesis.** Cada capacidad que agreguemos debe responder a un problema concreto que ya estamos viviendo, no a uno que podríamos vivir.
- **Procesos modelados explícitamente.** Si un flujo tiene etapas y roles, los modelamos como tales. No metemos todo en un solo agente "que se las arregle".
- **Humano en los puntos críticos.** Los gates humanos son parte del diseño, no excepciones. Empezamos con muchos gates y los vamos retirando cuando la confianza lo permita.
- **Trazabilidad desde el inicio.** Cada decisión y acción de los agentes queda registrada de forma que se pueda revisar, auditar y aprender de ella.
- **Acoplamiento honesto.** No vamos a abstraer prematuramente ni a fingir intercambiabilidad que no vamos a ejercer. Adoptamos un stack, lo usamos, y abstraemos solo cuando un cambio real nos lo exija.
- **Visibilidad para los líderes.** Quien lidera el equipo debe poder ver qué hacen los agentes, no como reporte ejecutivo sino como herramienta de trabajo.
- **Diseñar para 12 meses, no para 5 años.** El ecosistema de IA agentic cambia rápido. Vamos a tener que rehacer cosas. Asumirlo desde el principio nos libera de sobreingeniería.

### Lo que esta visión NO es

Para evitar confusiones, conviene decir explícitamente qué no estamos intentando hacer:

- **No es una plataforma genérica para todo software engineering.** Es una iniciativa enfocada en ciertos tipos de tareas dentro de un ciclo de desarrollo específico.
- **No es un reemplazo de las herramientas existentes.** SCM, CI/CD, infra, observabilidad y demás siguen siendo lo que son. ROBOK los usa, no los sustituye.
- **No es un kernel agnóstico de proveedores.** Vamos a tomar decisiones tecnológicas concretas y vivir con ellas.
- **No es un producto comercial.** Es una capacidad interna para mejorar cómo desarrollamos software en nuestra organización.

---

## Parte 2 — El primer paso (MVP)

### Qué vamos a construir

El primer agente de ROBOK va a resolver el proceso de **registro arquitectónico de aplicaciones y tecnologías**. Hoy en la organización existe un mecanismo para solicitar un ID de aplicación o tecnología, que luego se utiliza para crear repositorios, marcar infraestructura, configurar observabilidad y otros sistemas downstream. Ese flujo existe y funciona, pero tiene fricciones reconocibles: solicitudes mal completadas, decisiones de naming inconsistentes, falta de validación arquitectónica al momento del registro, retrabajo posterior.

El agente va a tomar una solicitud de registro, conducir un flujo estructurado para entenderla y validarla, contrastarla con los criterios y conocimiento de la gerencia de arquitectura, generar una propuesta de registro coherente, presentarla a un humano para aprobación, y ejecutar el registro una vez aprobado. Todo el flujo queda trazado.

### Por qué este caso de uso

Este caso reúne varias propiedades que lo hacen un buen primer paso:

- **Es un proceso real, repetitivo y con dueño claro.** No estamos inventando un problema.
- **Tiene roles identificables**: solicitante, validador arquitectónico, aprobador humano, ejecutor del registro. Eso permite ejercer en pequeño la idea de equipo de agentes con roles.
- **Tiene resultado verificable.** O el ID se creó correctamente y los sistemas downstream lo consumen, o no. No hay ambigüedad.
- **El blast radius es bajo.** No estamos tocando producción, no estamos haciendo deploys. Si algo sale mal, el costo es reversible.
- **Toca la cadena completa de la visión.** El ID es la puerta de entrada al ciclo de desarrollo: repos, infra, observabilidad. Si esto funciona, abrimos camino para los siguientes pasos.
- **Tiene valor para arquitectura.** Hoy el momento de pedir un ID es un momento donde se toman microdecisiones arquitectónicas sin acompañamiento. Meter criterio acá es alto retorno.

### Roles del MVP

El agente del MVP no es un solo agente monolítico. Internamente modela cuatro roles, que son la versión simplificada de los roles que después tendremos en el ciclo de desarrollo completo:

- **Intake.** Recibe la solicitud, entiende qué se está pidiendo, normaliza la información, identifica qué falta.
- **Validador arquitectónico.** Aplica las reglas, estándares y criterios de la gerencia de arquitectura. Detecta inconsistencias, duplicaciones con registros existentes, stacks no aprobados, falta de dueño técnico, cualquier señal de alerta.
- **Aprobador humano.** Es un rol humano, no un agente. Recibe la propuesta estructurada y aprueba, modifica o rechaza. Es el gate crítico del flujo.
- **Ejecutor.** Una vez aprobado, ejecuta el registro contra los sistemas correspondientes y deja el ID disponible.

Estos cuatro roles son intencionalmente simples. Lo importante no es la sofisticación de cada uno sino que el flujo los modele explícitamente, porque ese mismo modelo es el que vamos a extender después.

### Alcance explícito del MVP

**Lo que sí hace el MVP:**

- Recibe solicitudes de registro por un canal definido (a definir según lo que sea más práctico hoy).
- Conduce un flujo conversacional o estructurado para completar la información.
- Valida contra criterios de arquitectura definidos por la gerencia.
- Detecta posibles duplicaciones consultando los registros existentes.
- Genera una propuesta estructurada para revisión humana.
- Ejecuta el registro una vez aprobado.
- Registra trazabilidad completa de cada paso.

**Lo que NO hace el MVP:**

- No crea repositorios.
- No provisiona infraestructura.
- No configura observabilidad.
- No toma decisiones autónomas sin gate humano.
- No reemplaza el formulario o sistema de registro actual si la organización lo sigue requiriendo en paralelo.

Los sistemas downstream siguen consumiendo el ID por sus propios medios, como hoy. La integración con esos sistemas se evaluará en una etapa posterior, cuando este flujo base esté validado.

### Definition of done del MVP

El MVP estará listo cuando podamos demostrar lo siguiente:

- Procesa solicitudes reales de registro con un flujo end-to-end funcional.
- Un humano del equipo de arquitectura aprueba o modifica las propuestas antes de la ejecución.
- La tasa de propuestas que requieren modificación humana significativa es razonable y mejora con el tiempo.
- Cada solicitud queda trazada de forma que se pueda revisar después qué pasó y por qué.
- El tiempo promedio del flujo, comparado con el proceso actual, mejora de forma medible.
- El equipo que lo usa prefiere usarlo a no usarlo.

Antes de empezar a construir vamos a definir números concretos para cada uno de estos puntos. Sin esos números no hay forma honesta de saber si el MVP funcionó.

### Qué vamos a usar y qué no

Para el MVP adoptamos decisiones tecnológicas simples y nos comprometemos con ellas. No construimos abstracciones para soportar alternativas que probablemente no vamos a ejercer.

**Lo que sí necesitamos desde el día 1:**

- Un modelo de lenguaje, elegido y ya. Sin capa de abstracción de proveedores.
- Un framework de orquestación simple para modelar el flujo de los cuatro roles. Elegimos uno y nos comprometemos.
- Un mecanismo de tool invocation para conectarse al sistema de registro actual.
- Logs estructurados de cada paso y decisión, almacenados de forma que se puedan consultar.
- Un canal de aprobación humana, que puede ser tan simple como una notificación con dos botones.

**Lo que NO necesitamos en esta etapa:**

- Un planner dinámico. El flujo es conocido y se puede modelar como un workflow simple.
- Un policy engine sofisticado. Las reglas de validación arquitectónica pueden vivir como código o configuración estructurada.
- Adapters intercambiables de modelo o de runtime. Elegimos uno de cada y avanzamos.
- Memoria de largo plazo, blackboard model, diffing de traces, datasets de regresión, evaluation engine. Todo eso son capacidades que pueden tener sentido más adelante, cuando tengamos varios casos de uso y el dolor de mantenerlos consistentes aparezca de verdad.

Esta lista no es renuncia a esas capacidades. Es una decisión de no construirlas antes de necesitarlas.

---

## Parte 3 — Cómo se conecta el MVP con la visión

Es justo preguntarse: si el MVP es tan simple, ¿qué tiene que ver con la visión grande de un equipo de agentes desarrollando software?

La respuesta es que el MVP no es interesante por lo que hace, sino por **lo que aprendemos construyéndolo y por las piezas que deja instaladas** en la organización. Específicamente:

- **Modelo de proceso con roles.** El MVP nos obliga a modelar explícitamente un flujo con roles, que es la primitiva fundamental de la visión grande. Aprendemos a hacerlo con un caso simple antes de hacerlo con uno complejo.
- **Gate humano en producción.** Aprendemos cómo se siente trabajar con un humano aprobando acciones de un agente. Cuándo molesta, cuándo es necesario, cómo se diseña la interfaz de aprobación.
- **Trazabilidad real.** Construimos los hábitos de logging y revisión que después vamos a necesitar para gobernar a varios agentes en paralelo.
- **Conocimiento organizacional como contexto.** El validador arquitectónico tiene que consumir los criterios y estándares de la gerencia. Eso nos obliga a estructurar ese conocimiento de una forma que después sea reutilizable para otros agentes.
- **Confianza interna.** Si el MVP funciona y el equipo lo adopta, ganamos espacio político y reputacional para el siguiente paso. Si fracasa, fracasa barato.

Cuando el MVP esté maduro y queramos dar el siguiente paso —probablemente extender el flujo a creación automática de repos, o agregar un agente que acompañe el diseño antes del registro, o algo distinto que aparezca como el siguiente dolor más grande— vamos a tener una base honesta para decidir qué piezas del documento de capacidades originales hacen falta de verdad y cuáles eran sobreingeniería.

---

## Parte 4 — Qué viene después del MVP

No es momento de planificar en detalle el roadmap post-MVP, pero sí de listar las direcciones plausibles para que se vea cómo la visión se va construyendo:

- **Extender hacia abajo en la cadena**: agregar capacidades de creación de repos, configuración inicial de infra, configuración de observabilidad. Convertir el ID en una verdadera puerta de entrada automatizada.
- **Extender hacia arriba en la cadena**: agregar un agente de acompañamiento al diseño, antes del registro. Apoyar la elaboración de propuestas arquitectónicas, contrastarlas con decisiones previas, sugerir reutilización.
- **Agregar nuevos roles al equipo**: empezar a meter agentes en otras etapas del ciclo de desarrollo, comenzando por las historias de usuario más estructuradas y predecibles.
- **Mejorar las capacidades comunes**: en algún momento, varios agentes van a necesitar el mismo conocimiento, las mismas trazas, los mismos gates. Ahí va a aparecer la necesidad real de capacidades comunes, y recién ahí las construimos. No antes.

Cada uno de estos pasos será evaluado con el mismo criterio que el MVP: ¿hay dolor real, hay un usuario con autoridad para experimentar, hay un definition of done honesto, y se puede construir sin sobreingeniería?

---

## Criterios para matar el proyecto

Un proyecto que no se puede matar termina siendo una caja sin fondo. Estos son los criterios bajo los cuales reconoceríamos que ROBOK no debe seguir:

- Si el MVP no logra que el equipo de arquitectura prefiera usarlo a no usarlo, dentro de un plazo razonable.
- Si el costo de mantenimiento del flujo supera el ahorro real generado, sin perspectiva clara de mejora.
- Si aparece un producto comercial maduro que cubre el caso de uso con calidad equivalente y menor costo total.
- Si los aprendizajes del MVP indican que el modelo de agentes con roles no es la abstracción correcta para nuestro contexto.

Reconocer estos criterios no es pesimismo. Es disciplina. Si ROBOK no aporta valor, queremos saberlo rápido y barato.

---

## Cierre

ROBOK tiene una visión ambiciosa de mediano plazo y un primer paso modesto y concreto. La distancia entre ambos se cubre con disciplina: construyendo solo lo que el caso de uso actual requiere, dejando trazabilidad y aprendizajes que sirvan al siguiente paso, y resistiendo la tentación de diseñar hoy la plataforma que vamos a necesitar dentro de dos años.

El éxito de ROBOK no se va a medir por la sofisticación de su arquitectura interna. Se va a medir por si el equipo de arquitectura, y después los equipos de desarrollo, terminan trabajando mejor con ROBOK que sin él.
