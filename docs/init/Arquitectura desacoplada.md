~~~mermaid
flowchart TB
    U["Usuario / Developer / Architect"] --> C["Canales de entrada"]
    C --> K["ROBOK Kernel - Control plane in-house"]

    subgraph CORE["Componentes internos ROBOK"]
        IR["Intent Router"]
        PL["Planner"]
        CM["Context Manager"]
        OR["Orchestrator"]
        HE["Handoff Engine"]
        TG["Tool Registry"]
        PE["Policy Engine"]
        TR["Trace & Replay Engine"]
        EV["Evaluation Engine"]
    end

    K --> IR
    IR --> PL
    PL --> OR
    OR --> CM
    OR --> HE
    OR --> TG
    OR --> TR
    TR --> EV

    PE --> PL
    PE --> OR
    PE --> TG

    subgraph ADAPTERS["Adapters intercambiables"]
        LLM["Model Providers"]
        AG["Agent Runtimes"]
        OBS["Observability Sinks"]
        RAG["Knowledge Stores / RAG"]
        ENG["Engineering Capability Providers"]
        SEC["Security / Governance Providers"]
    end

    CM --> RAG
    OR --> AG
    OR --> LLM
    TR --> OBS
    EV --> OBS
    TG --> ENG
    TG --> SEC
    PE --> SEC

    subgraph CAP["Capacidades reales de Software Engineering"]
        CAP1["Repositorios / SCM"]
        CAP2["CI/CD"]
        CAP3["Cloud / Infra"]
        CAP4["Kubernetes"]
        CAP5["Secrets / Config"]
        CAP6["Feature flags"]
        CAP7["Seguridad"]
        CAP8["Costos"]
        CAP9["Docs / Runbooks"]
        CAP10["Gestión del trabajo"]
    end

    ENG --> CAP1
    ENG --> CAP2
    ENG --> CAP3
    ENG --> CAP4
    ENG --> CAP5
    ENG --> CAP6
    ENG --> CAP7
    ENG --> CAP8
    ENG --> CAP9
    ENG --> CAP10
    SEC --> CAP7
~~~
