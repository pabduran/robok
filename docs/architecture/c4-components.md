# C4 — Diagrama de Componentes

Desglosa los módulos internos del contenedor **ROBOK Application** y sus dependencias.

```mermaid
C4Component
    title ROBOK Application — Componentes

    Container_Boundary(app, "ROBOK Application (Python 3.12)") {

        Component(entrypoint, "main.py / run_local.py", "Python", "Entry point. Instancia todos los adapters e inyecta los ports en el Workflow. Arranca el Slack bot (Socket Mode) o el CLI local.")

        Boundary(domain, "Domain Layer — nunca importa de infra/") {
            Component(workflow, "Workflow", "Python", "Orquestador del flujo completo. Máquina de estados: intake → validación → aprobación → ejecución. Recibe todos los ports por constructor.")
            Component(intake, "IntakeRole", "Python", "Normaliza campos (strip, lowercase). Valida completitud. Transiciona Solicitud: borrador → en_validacion.")
            Component(validator, "ValidatorRole", "Python", "Aplica criterios arquitectónicos: duplicados, stack aprobado, naming, dueño técnico. Genera Propuesta con ResultadoValidacion[].")
            Component(executor, "ExecutorRole", "Python", "Ejecuta el registro en el sistema downstream tras la aprobación. Transiciona: ejecutando → completada | rechazada.")
            Component(models, "Models", "Python dataclasses", "Solicitud · Propuesta · ResultadoValidacion · Decision · EventoTraza · CriteriosArquitectura")
            Component(ports, "Ports", "Python ABC", "LLMPort · StoragePort · NotificationPort · RegistrationSystemPort")
        }

        Boundary(infra, "Infrastructure Layer — adapters concretos") {
            Component(llm_adapter, "AnthropicLLMAdapter", "anthropic SDK", "Implementa LLMPort. Llama a claude-sonnet-4-6. Maneja timeouts y errores de API.")
            Component(storage_adapter, "SQLiteStorageAdapter", "SQLAlchemy Core", "Implementa StoragePort. Tablas: solicitudes, propuestas, decisiones, eventos_traza. Carga criterios desde YAML.")
            Component(slack_adapter, "SlackNotificationAdapter", "slack-bolt", "Implementa NotificationPort. Intake conversacional con máquina de estados por user_id. Aprobación vía Block Kit + modales.")
            Component(reg_adapter, "StubRegistrationAdapter", "Python", "Implementa RegistrationSystemPort. Genera IDs de prueba (STUB-XXXXXXXX). Listo para reemplazar con API real.")
        }

        Boundary(criteria, "Criteria — reglas de la gerencia (YAML)") {
            Component(yaml_stacks, "stacks_aprobados.yaml", "YAML", "Lenguajes, frameworks, DBs e infraestructura aprobados por la gerencia.")
            Component(yaml_naming, "convenciones_naming.yaml", "YAML", "Separador, longitud min/max, prefijos por tipo (APP-, TECH-).")
            Component(yaml_dominios, "dominios_negocio.yaml", "YAML", "Dominios de negocio válidos para clasificar solicitudes.")
        }
    }

    Rel(entrypoint, workflow, "Instancia e inyecta todos los ports")
    Rel(entrypoint, llm_adapter, "Instancia")
    Rel(entrypoint, storage_adapter, "Instancia")
    Rel(entrypoint, slack_adapter, "Instancia")
    Rel(entrypoint, reg_adapter, "Instancia")

    Rel(workflow, intake, "Delega procesamiento de intake")
    Rel(workflow, validator, "Delega validación arquitectónica")
    Rel(workflow, executor, "Delega ejecución del registro")
    Rel(workflow, ports, "Usa únicamente ports abstraídos")

    Rel(intake, models, "Crea y transiciona Solicitud")
    Rel(validator, models, "Lee Solicitud; crea Propuesta y ResultadoValidacion[]")
    Rel(executor, models, "Lee Propuesta y Decision; registra EventoTraza")

    Rel(llm_adapter, ports, "Implementa LLMPort")
    Rel(storage_adapter, ports, "Implementa StoragePort")
    Rel(storage_adapter, yaml_stacks, "Carga al inicializar")
    Rel(storage_adapter, yaml_naming, "Carga al inicializar")
    Rel(storage_adapter, yaml_dominios, "Carga al inicializar")
    Rel(slack_adapter, ports, "Implementa NotificationPort")
    Rel(reg_adapter, ports, "Implementa RegistrationSystemPort")
```

## Regla de dependencia

```
entrypoint → infra/ → ports ← domain/
```

`domain/` solo conoce los ports abstractos. Nunca importa un adapter concreto. La dirección de las dependencias apunta siempre hacia adentro del dominio.

## Criterios como código

Los YAML en `robok/criteria/` son la fuente de verdad de las reglas de la gerencia. `SQLiteStorageAdapter` los carga una vez al iniciar y los expone al dominio vía `StoragePort.obtener_criterios()`. Cambiar una regla = editar el YAML, sin tocar código.
