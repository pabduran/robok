# Decisiones Arquitectónicas — Clean Architecture (Hexagonal Pragmático)

**Fecha**: 2026-05-06
**Estado**: Aprobado
**Alcance**: MVP de registro arquitectónico y todo desarrollo futuro del proyecto ROBOK

---

## Contexto y motivación

ROBOK construye agentes de IA que interactúan con infraestructura externa: un modelo de lenguaje (LLM), un sistema de registro downstream, canales de notificación y almacenamiento persistente. Sin una estructura clara, la lógica de negocio (los 4 roles del flujo) termina enredada con los detalles de implementación (qué LLM, qué base de datos, qué canal de notificación).

El objetivo de este documento es establecer las reglas de organización del código antes de escribir la primera línea, de forma que el equipo tenga un referente claro y consistente.

---

## Patrón adoptado: Hexagonal Pragmático (Opción B)

Se adopta una versión pragmática de Clean Architecture / Ports & Adapters con dos capas explícitas. No se implementa la versión completa de Clean Architecture con cuatro capas y DI container, porque el MVP no justifica ese overhead hoy. Se deja la puerta abierta para evolucionar cuando el dolor real lo exija.

### Principio central

> **El código de dominio no depende de infraestructura. Nunca.**

La dependencia va en una sola dirección:

```
infra/ → depende de → domain/
domain/ → NO importa nada de infra/
```

---

## Estructura de directorios

```
robok/
├── domain/
│   ├── models.py              # entidades del dominio
│   ├── ports.py               # interfaces abstractas (los "puertos")
│   ├── roles/
│   │   ├── intake.py          # lógica del rol Intake
│   │   ├── validator.py       # lógica del rol Validador
│   │   └── executor.py        # lógica del rol Ejecutor
│   └── workflow.py            # orquesta los 4 roles y los estados
│
└── infra/
    ├── llm_adapter.py             # LLMPort → Anthropic SDK
    ├── storage_adapter.py         # StoragePort → PostgreSQL / SQLite
    ├── notification_adapter.py    # NotificationPort → Slack / email
    └── registration_adapter.py   # RegistrationSystemPort → API del sistema actual
```

### Regla de oro para cualquier archivo nuevo

Antes de crear un archivo, preguntarse: ¿este código necesita conocer detalles de infraestructura (SDK, credenciales, URLs, queries)? Si sí → va en `infra/`. Si no → va en `domain/`.

---

## Los 4 puertos

Los puertos son interfaces abstractas definidas en `domain/ports.py`. Expresan lo que el dominio necesita del mundo exterior, sin saber cómo se implementa.

```python
# domain/ports.py

from abc import ABC, abstractmethod
from .models import Solicitud, Propuesta, Decisión, EventoTraza, CriteriosArquitectura

class LLMPort(ABC):
    """Invocación del modelo de lenguaje para los roles Intake y Validador."""
    @abstractmethod
    def completar(self, prompt: str, contexto: dict) -> str: ...

class StoragePort(ABC):
    """Persistencia de solicitudes, trazas y criterios arquitectónicos."""
    @abstractmethod
    def guardar_solicitud(self, solicitud: Solicitud) -> None: ...
    @abstractmethod
    def obtener_solicitud(self, id: str) -> Solicitud: ...
    @abstractmethod
    def registrar_evento(self, evento: EventoTraza) -> None: ...
    @abstractmethod
    def obtener_criterios(self) -> CriteriosArquitectura: ...
    @abstractmethod
    def buscar_registros_similares(self, nombre: str) -> list[str]: ...

class NotificationPort(ABC):
    """Envío de propuestas al arquitecto aprobador y notificaciones al solicitante."""
    @abstractmethod
    def enviar_propuesta_a_arquitecto(self, propuesta: Propuesta) -> None: ...
    @abstractmethod
    def notificar_solicitante(self, solicitud_id: str, mensaje: str) -> None: ...

class RegistrationSystemPort(ABC):
    """Ejecución del registro en el sistema downstream una vez aprobado."""
    @abstractmethod
    def ejecutar_registro(self, propuesta: Propuesta) -> str: ...
```

### Una implementación por puerto (por ahora)

Hoy cada puerto tiene una sola implementación concreta en `infra/`. No se construyen múltiples adapters para simular intercambiabilidad que no se va a ejercer. Si en el futuro se necesita cambiar de Anthropic a otro LLM, el cambio se limita a `llm_adapter.py` sin tocar el dominio.

---

## Entidades del dominio (`domain/models.py`)

Estas son las entidades centrales del sistema. Viven en `domain/` porque son conocimiento de negocio, no de infraestructura.

| Entidad | Descripción |
|---|---|
| `Solicitud` | El trámite iniciado por el solicitante. Tiene estado y ciclo de vida completo. |
| `Propuesta` | Versión validada y estructurada de la solicitud, lista para revisión humana. |
| `Decisión` | Acción del arquitecto aprobador: aprobar / modificar / rechazar, con motivo y timestamp. |
| `EventoTraza` | Registro inmutable de cada acción del flujo. Nunca se modifica, solo se agrega. |
| `CriteriosArquitectura` | Reglas de validación (stacks aprobados, convenciones de naming). Es conocimiento de negocio — su *fuente* (YAML, tabla) es infraestructura; el modelo en sí es dominio. |

### Estados de `Solicitud`

```
borrador → en_validacion → pendiente_aprobacion → ejecutando → completada
                                                             → rechazada
```

El estado es la fuente de verdad del flujo. Si el proceso se interrumpe, el workflow puede retomarse desde el último estado persistido.

---

## Flujo de datos a través de los 4 roles

`workflow.py` recibe los ports al construirse (dependency injection por parámetro, sin container) y orquesta el flujo:

```
Solicitud entra
    │
    ▼
[Intake]
  · LLMPort.completar()            → normaliza y completa los campos
  · StoragePort.guardar_solicitud() → persiste estado "en_intake"
  · StoragePort.registrar_evento()  → traza del paso
    │
    ▼
[Validador]
  · StoragePort.obtener_criterios()         → carga las reglas de arquitectura
  · StoragePort.buscar_registros_similares() → detecta posibles duplicados
  · LLMPort.completar()                     → analiza la solicitud contra los criterios
  · genera Propuesta con alertas si las hay
  · StoragePort.registrar_evento()          → traza del paso
    │
    ▼
[Aprobador humano]  ← NO es un agente. Es un rol humano.
  · NotificationPort.enviar_propuesta_a_arquitecto()
  · workflow persiste estado "pendiente_aprobacion" y espera
  · cuando llega Decisión del arquitecto → workflow reanuda
    │
    ▼
[Ejecutor]
  · RegistrationSystemPort.ejecutar_registro() → crea el ID en el sistema
  · NotificationPort.notificar_solicitante()   → confirma al solicitante
  · StoragePort.registrar_evento()             → traza final
```

### Inyección de dependencias

`workflow.py` no instancia adapters directamente. Los recibe como parámetros:

```python
# Así se construye en el punto de entrada de la aplicación (main / app factory)
workflow = Workflow(
    llm=AnthropicAdapter(api_key=...),
    storage=PostgresAdapter(conn_string=...),
    notifications=SlackAdapter(token=...),
    registration=RegistrationAPIAdapter(base_url=...),
)
```

El dominio nunca ve `AnthropicAdapter`, `PostgresAdapter` ni ningún nombre concreto.

---

## Testeo

El valor principal de este patrón es que **toda la lógica de los 4 roles es testeable sin infraestructura real**.

```python
# Test de dominio puro — sin LLM real, sin BD, sin Slack, sin sistema de registro
def test_validador_detecta_duplicado():
    llm_mock = LLMPortMock(respuesta="stack aprobado, naming correcto")
    storage_mock = StoragePortMock(similares=["APP-001-payments"])

    workflow = Workflow(llm=llm_mock, storage=storage_mock, ...)
    propuesta = workflow.validar(solicitud_de_prueba)

    assert propuesta.tiene_alerta_duplicado is True
    assert "APP-001-payments" in propuesta.alertas
```

### Dos tipos de tests, separados

| Tipo | Qué usa | Cuándo corre |
|---|---|---|
| Tests de dominio | Mocks de los ports | En cada commit, rápido |
| Tests de integración | Infraestructura real | En CI, antes de merge |

Los tests de dominio deben correr en milisegundos. Si un test de dominio necesita credenciales o conexión de red, algo está mal.

---

## Reglas que el equipo debe respetar

1. **Ningún import de `infra/` dentro de `domain/`**. Si lo ves, es un bug de arquitectura.
2. **Los ports se definen en `domain/ports.py`**. No se crean interfaces en `infra/`.
3. **Un adapter por port en el MVP**. No se crean adapters alternativos antes de necesitarlos.
4. **Los criterios de arquitectura son dominio**. El modelo `CriteriosArquitectura` vive en `domain/models.py`; solo su fuente de datos es infraestructura.
5. **La aprobación humana es un estado, no un port**. El arquitecto aprobador no se abstrae como interfaz — es un actor externo que interactúa a través de `NotificationPort` y devuelve una `Decisión`.
6. **Trazabilidad en cada paso**. Todo rol debe terminar llamando a `StoragePort.registrar_evento()`. Sin excepción.

---

## Lo que este documento NO define

- Qué LLM usar (eso va en la decisión tecnológica del MVP)
- Qué base de datos usar para el storage
- Qué canal usar para notificaciones al arquitecto
- El formato exacto de los prompts de cada rol

Esas decisiones se toman en el proceso de especificación técnica de cada feature (`/speckit-plan`), no aquí.

---

## Relación con la constitución del proyecto

Este patrón es compatible con el Principio V de la constitución ("Acoplamiento honesto — sin abstracciones prematuras") porque:

- Se adopta un stack concreto por port y se usa directamente
- No se construyen adapters alternativos para simular intercambiabilidad
- Los ports (interfaces) se definen porque los necesitamos para testear, no para fingir flexibilidad que no ejerceremos
- Si en el futuro hay que cambiar un adapter, el cambio está acotado a un solo archivo en `infra/`

**Version**: 1.0.0 | **Aprobado por**: Pablo Durán | **Fecha**: 2026-05-06
