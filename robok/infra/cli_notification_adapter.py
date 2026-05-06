from __future__ import annotations
from robok.domain.models import Decision, Propuesta
from robok.domain.ports import NotificationPort

VERDE = "\033[92m"
AMARILLO = "\033[93m"
ROJO = "\033[91m"
CYAN = "\033[96m"
NEGRITA = "\033[1m"
RESET = "\033[0m"


class CLINotificationAdapter(NotificationPort):
    """Adapter de notificaciones para pruebas locales via terminal."""

    def __init__(self, arquitecto_id: str = "arquitecto-local"):
        self._arquitecto_id = arquitecto_id

    def enviar_propuesta_a_arquitecto(self, propuesta: Propuesta) -> None:
        print(f"\n{NEGRITA}{'─' * 60}{RESET}")
        print(f"{NEGRITA}{CYAN}  PROPUESTA DE REGISTRO ARQUITECTÓNICO{RESET}")
        print(f"{NEGRITA}{'─' * 60}{RESET}")
        print(f"  ID propuesta : {propuesta.id[:8]}...")
        print(f"  Nombre       : {NEGRITA}{propuesta.nombre_normalizado}{RESET}")
        print()
        print(f"  {NEGRITA}Validaciones:{RESET}")
        for v in propuesta.validaciones:
            icono = f"{VERDE}✅{RESET}" if v.paso else f"{AMARILLO}⚠️ {RESET}"
            print(f"    {icono}  [{v.tipo:8}] {v.detalle}")
            if v.ids_similares:
                for sim in v.ids_similares:
                    print(f"              → similar: {sim}")
        print(f"{NEGRITA}{'─' * 60}{RESET}")

    def solicitar_decision(self, propuesta: Propuesta) -> Decision:
        if propuesta.tiene_alertas:
            print(f"\n{AMARILLO}⚠️  Esta propuesta tiene alertas. Revisalas antes de decidir.{RESET}")

        print(f"\n{NEGRITA}¿Qué hacemos con esta propuesta?{RESET}")
        print(f"  {VERDE}[a]{RESET} Aprobar")
        print(f"  {AMARILLO}[m]{RESET} Pedir modificaciones")
        print(f"  {ROJO}[r]{RESET} Rechazar")

        while True:
            opcion = input("\nTu decisión [a/m/r]: ").strip().lower()
            if opcion in ("a", "m", "r"):
                break
            print("  Ingresá a, m o r.")

        accion_map = {"a": "aprobar", "m": "modificar", "r": "rechazar"}
        accion = accion_map[opcion]

        observaciones = ""
        if opcion in ("m", "r"):
            observaciones = input("Observaciones (requerido): ").strip()
            while not observaciones:
                observaciones = input("  Ingresá las observaciones: ").strip()

        return Decision(
            propuesta_id=propuesta.id,
            accion=accion,
            arquitecto_id=self._arquitecto_id,
            observaciones=observaciones,
        )

    def notificar_solicitante(self, solicitud_id: str, mensaje: str) -> None:
        print(f"\n{CYAN}📬 Notificación al solicitante:{RESET} {mensaje}")
