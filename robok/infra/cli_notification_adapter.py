from __future__ import annotations
from robok.domain.models import Decision, Propuesta, Solicitud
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

    def solicitar_edicion(self, solicitud: Solicitud, feedback_previo: str) -> dict:
        print(f"\n{NEGRITA}{'─' * 60}{RESET}")
        print(f"{NEGRITA}{CYAN}  EDITANDO SOLICITUD{RESET}")
        print(f"{NEGRITA}{'─' * 60}{RESET}")
        print(f"  ID: {solicitud.id[:8]}...")

        if feedback_previo:
            print(f"\n{AMARILLO}{NEGRITA}⚠️  Feedback del arquitecto:{RESET}")
            print(f"  \"{feedback_previo}\"")
        else:
            print(f"\n{CYAN}  Sin observaciones del arquitecto.{RESET}")

        print(f"\n  Podés modificar cualquier campo. {NEGRITA}Enter sin texto = sin cambio.{RESET}\n")

        campos_editados: dict = {}

        def pedir(prompt: str, actual, campo: str) -> None:
            hint = f"[{actual}]" if actual else "[vacío]"
            valor = input(f"  {prompt} {hint}: ").strip()
            if valor:
                campos_editados[campo] = valor

        def pedir_lista(prompt: str, actual: list, campo: str) -> None:
            hint = f"[{', '.join(actual)}]" if actual else "[vacío]"
            valor = input(f"  {prompt} (separados por coma) {hint}: ").strip()
            if valor:
                campos_editados[campo] = [x.strip() for x in valor.split(",") if x.strip()]

        tipo_actual = solicitud.tipo or ""
        valor_tipo = input(f"  Tipo [aplicacion/tecnologia] [{tipo_actual}]: ").strip().lower()
        if valor_tipo and valor_tipo in ("aplicacion", "tecnologia"):
            campos_editados["tipo"] = valor_tipo

        pedir("Nombre propuesto", solicitud.nombre_propuesto, "nombre_propuesto")
        pedir("Propósito", solicitud.proposito, "proposito")
        pedir_lista("Stack tecnológico", solicitud.stack_declarado, "stack_declarado")
        pedir("Dueño técnico", solicitud.dueno_tecnico, "dueno_tecnico")
        pedir("Área de negocio (opcional)", solicitud.area_negocio, "area_negocio")

        print(f"\n{NEGRITA}{'─' * 60}{RESET}")
        confirmacion = input("¿Confirmar edición y re-enviar? [s/n]: ").strip().lower()
        if confirmacion != "s":
            print(f"{AMARILLO}Edición cancelada. La solicitud permanece en borrador.{RESET}")
            return {}

        return campos_editados
