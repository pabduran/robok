"""Script para probar el flujo de registro arquitectónico localmente.

Corre sin Slack ni API key de Anthropic.
Uso:
  uv run python run_local.py                                        # nueva solicitud
  uv run python run_local.py --retomar --solicitante <id>           # retomar via listing
  uv run python run_local.py --retomar --solicitante <id> --solicitud-id <uuid>
"""
from __future__ import annotations
import argparse
import logging
import os
from pathlib import Path

logging.basicConfig(level=logging.WARNING)

from robok.domain.models import Solicitud
from robok.domain.workflow import Workflow, SolicitudRechazada, SolicitudRequiereModificaciones, SolicitudNoRetomable
from robok.infra.cli_notification_adapter import CLINotificationAdapter
from robok.infra.llm_adapter import AnthropicLLMAdapter
from robok.infra.registration_adapter import StubRegistrationAdapter
from robok.infra.storage_adapter import SQLiteStorageAdapter
from robok.domain.roles.intake import CamposIncompletos

VERDE = "\033[92m"
ROJO = "\033[91m"
CYAN = "\033[96m"
NEGRITA = "\033[1m"
AMARILLO = "\033[93m"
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


def _banner(titulo: str) -> None:
    print(f"\n{NEGRITA}{CYAN}{'═' * 60}{RESET}")
    print(f"{NEGRITA}{CYAN}   ROBOK — {titulo}{RESET}")
    print(f"{NEGRITA}{CYAN}{'═' * 60}{RESET}\n")


def _wiring() -> tuple[Workflow, SQLiteStorageAdapter, CLINotificationAdapter]:
    storage = SQLiteStorageAdapter(
        database_url="sqlite:///./robok.db",
        criteria_dir=CRITERIA_DIR,
    )
    notifications = CLINotificationAdapter(arquitecto_id="arquitecto-local")
    registration = StubRegistrationAdapter()
    workflow = Workflow(
        llm=None,
        storage=storage,
        notifications=notifications,
        registration=registration,
    )
    return workflow, storage, notifications


def flujo_nueva_solicitud(workflow: Workflow) -> None:
    _banner("Registro Arquitectónico (modo local)")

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
        print(f"\n{AMARILLO}✏️  Solicitud devuelta para modificaciones{RESET}")
        print(f"   Qué corregir: {e.observaciones}")
        print(f"   ID de solicitud: {NEGRITA}{solicitud.id}{RESET}")
        print(f"\n   Para retomar: uv run python run_local.py --retomar --solicitante usuario-local --solicitud-id {solicitud.id}")

    print()


def flujo_retomar(workflow: Workflow, storage: SQLiteStorageAdapter, solicitante_id: str, solicitud_id: str | None) -> None:
    _banner("Retomar Solicitud en Borrador")

    if solicitud_id:
        _retomar_directo(workflow, solicitante_id, solicitud_id)
    else:
        _retomar_via_listing(workflow, storage, solicitante_id)


def _retomar_directo(workflow: Workflow, solicitante_id: str, solicitud_id: str) -> None:
    print(f"{CYAN}Retomando solicitud {solicitud_id[:8]}...{RESET}\n")
    try:
        id_registrado = workflow.retomar_solicitud(solicitud_id, solicitante_id)
        print(f"\n{VERDE}{NEGRITA}✅ Registro completado exitosamente{RESET}")
        print(f"   ID asignado: {NEGRITA}{id_registrado}{RESET}")
    except SolicitudNoRetomable as e:
        print(f"\n{ROJO}❌ {e.motivo}{RESET}")
    except SolicitudRechazada as e:
        print(f"\n{ROJO}❌ Solicitud rechazada: {e.motivo}{RESET}")
    except SolicitudRequiereModificaciones as e:
        print(f"\n{AMARILLO}✏️  El arquitecto pidió más cambios: {e.observaciones}{RESET}")
        print(f"   Para retomar de nuevo: uv run python run_local.py --retomar --solicitante {solicitante_id} --solicitud-id {solicitud_id}")
    except KeyError:
        print(f"\n{ROJO}❌ Solicitud no encontrada: {solicitud_id}{RESET}")
    print()


def _retomar_via_listing(workflow: Workflow, storage: SQLiteStorageAdapter, solicitante_id: str) -> None:
    borradores = storage.listar_borradores_de_solicitante(solicitante_id)

    if not borradores:
        print(f"No tenés solicitudes en borrador, {solicitante_id}.")
        print(f"Para iniciar una nueva solicitud: uv run python run_local.py")
        return

    print(f"Borradores pendientes para: {NEGRITA}{solicitante_id}{RESET}\n")
    for i, s in enumerate(borradores, 1):
        nombre = s.nombre_propuesto or "Sin nombre aún"
        fecha = s.creada_en.strftime("%Y-%m-%d")
        print(f"  [{i}] {NEGRITA}{nombre}{RESET}  (creada: {fecha})")
        print(f"      ID: {s.id}")

    print()
    while True:
        eleccion = input(f"Seleccioná el número a retomar [1-{len(borradores)}]: ").strip()
        if eleccion.isdigit() and 1 <= int(eleccion) <= len(borradores):
            solicitud_elegida = borradores[int(eleccion) - 1]
            break
        print(f"  Ingresá un número entre 1 y {len(borradores)}.")

    print()
    _retomar_directo(workflow, solicitante_id, solicitud_elegida.id)


def main() -> None:
    parser = argparse.ArgumentParser(description="ROBOK — Registro Arquitectónico (modo local)")
    parser.add_argument("--retomar", action="store_true", help="Retomar una solicitud en borrador")
    parser.add_argument("--solicitante", type=str, help="ID del solicitante (requerido con --retomar)")
    parser.add_argument("--solicitud-id", type=str, dest="solicitud_id", help="ID de solicitud específica a retomar")
    args = parser.parse_args()

    workflow, storage, _ = _wiring()

    if args.retomar:
        if not args.solicitante:
            parser.error("--retomar requiere --solicitante")
        flujo_retomar(workflow, storage, args.solicitante, args.solicitud_id)
    else:
        flujo_nueva_solicitud(workflow)


if __name__ == "__main__":
    main()
