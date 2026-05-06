"""Script para probar el flujo de registro arquitectónico localmente.

Corre sin Slack ni API key de Anthropic.
Uso: uv run python run_local.py
"""
from __future__ import annotations
import logging
import os
from pathlib import Path

logging.basicConfig(level=logging.WARNING)  # silenciar logs en CLI

from robok.domain.models import Solicitud
from robok.domain.workflow import Workflow, SolicitudRechazada, SolicitudRequiereModificaciones
from robok.infra.cli_notification_adapter import CLINotificationAdapter
from robok.infra.llm_adapter import AnthropicLLMAdapter
from robok.infra.registration_adapter import StubRegistrationAdapter
from robok.infra.storage_adapter import SQLiteStorageAdapter
from robok.domain.roles.intake import CamposIncompletos

VERDE = "\033[92m"
ROJO = "\033[91m"
CYAN = "\033[96m"
NEGRITA = "\033[1m"
RESET = "\033[0m"

CRITERIA_DIR = str(Path(__file__).parent / "robok" / "criteria")


def pedir_campo(prompt: str, requerido: bool = True) -> str:
    while True:
        valor = input(f"  {prompt}: ").strip()
        if valor or not requerido:
            return valor
        print("    Este campo es requerido.")


def pedir_lista(prompt: str) -> list[str]:
    while True:
        valor = input(f"  {prompt} (separados por coma): ").strip()
        items = [x.strip() for x in valor.split(",") if x.strip()]
        if items:
            return items
        print("    Ingresá al menos una tecnología.")


def main() -> None:
    print(f"\n{NEGRITA}{CYAN}{'═' * 60}{RESET}")
    print(f"{NEGRITA}{CYAN}   ROBOK — Registro Arquitectónico (modo local){RESET}")
    print(f"{NEGRITA}{CYAN}{'═' * 60}{RESET}\n")

    # Wiring de adapters
    storage = SQLiteStorageAdapter(
        database_url="sqlite:///./robok.db",
        criteria_dir=CRITERIA_DIR,
    )
    notifications = CLINotificationAdapter(arquitecto_id="arquitecto-local")
    registration = StubRegistrationAdapter()

    # LLM: no requerido para flujo CLI — se usa None
    # Para el flujo Slack (texto libre) se necesita ANTHROPIC_API_KEY
    llm = None  # type: ignore

    workflow = Workflow(
        llm=llm,
        storage=storage,
        notifications=notifications,
        registration=registration,
    )

    # Recolectar datos de la solicitud
    print(f"{NEGRITA}Completá los datos de tu solicitud:{RESET}\n")

    tipo = ""
    while tipo not in ("aplicacion", "tecnologia"):
        tipo = input("  Tipo [aplicacion/tecnologia]: ").strip().lower()
        if tipo not in ("aplicacion", "tecnologia"):
            print("    Ingresá 'aplicacion' o 'tecnologia'.")

    nombre = pedir_campo("Nombre propuesto (sin espacios, ej: payments-gateway)")
    proposito = pedir_campo("¿Para qué sirve? (una o dos oraciones)")
    stack = pedir_lista("Stack tecnológico (ej: python, fastapi, postgresql)")
    dueno = pedir_campo("Dueño técnico (nombre o usuario, sin @)")
    area = pedir_campo("Área de negocio (opcional, Enter para omitir)", requerido=False)

    solicitud = Solicitud(
        solicitante="usuario-local",
        canal_origen="cli:local",
        tipo=tipo,
        nombre_propuesto=nombre,
        proposito=proposito,
        stack_declarado=stack,
        dueno_tecnico=dueno,
        area_negocio=area or None,
    )

    print(f"\n{CYAN}Procesando solicitud...{RESET}")

    try:
        id_registrado = workflow.procesar_solicitud(solicitud)
        print(f"\n{VERDE}{NEGRITA}✅ Registro completado exitosamente{RESET}")
        print(f"   ID asignado: {NEGRITA}{id_registrado}{RESET}")
        print(f"   Solicitud  : {solicitud.id[:8]}...")

    except CamposIncompletos as e:
        print(f"\n{ROJO}❌ Campos incompletos: {', '.join(e.campos)}{RESET}")

    except SolicitudRechazada as e:
        print(f"\n{ROJO}❌ Solicitud rechazada{RESET}")
        print(f"   Motivo: {e.motivo}")

    except SolicitudRequiereModificaciones as e:
        print(f"\n{ROJO}✏️  Solicitud devuelta para modificaciones{RESET}")
        print(f"   Qué corregir: {e.observaciones}")

    print()


if __name__ == "__main__":
    main()
