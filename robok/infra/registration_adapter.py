from __future__ import annotations
import logging
import uuid

from robok.domain.models import Propuesta
from robok.domain.ports import RegistrationSystemPort

logger = logging.getLogger(__name__)


class StubRegistrationAdapter(RegistrationSystemPort):
    """Adapter stub para el sistema de registro downstream.

    Loguea la acción y retorna un ID simulado. Reemplazar por el adapter
    real cuando se conozca la interfaz del sistema downstream.
    """

    def ejecutar_registro(self, propuesta: Propuesta) -> str:
        id_generado = f"STUB-{uuid.uuid4().hex[:8].upper()}"
        logger.info(
            "STUB: Registro ejecutado — nombre=%s id_generado=%s solicitud_id=%s",
            propuesta.nombre_normalizado,
            id_generado,
            propuesta.solicitud_id,
        )
        return id_generado
