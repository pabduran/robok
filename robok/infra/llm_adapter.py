from __future__ import annotations
import json
import logging

import anthropic

from robok.domain.ports import LLMPort

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 1024


class AnthropicLLMAdapter(LLMPort):
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL):
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model

    def completar(self, prompt: str, contexto: dict) -> str:
        contexto_str = json.dumps(contexto, ensure_ascii=False, indent=2)
        mensaje_completo = f"{prompt}\n\nContexto:\n{contexto_str}"

        logger.debug("LLM request — model=%s prompt_chars=%d", self._model, len(mensaje_completo))

        try:
            respuesta = self._client.messages.create(
                model=self._model,
                max_tokens=MAX_TOKENS,
                messages=[{"role": "user", "content": mensaje_completo}],
            )
        except anthropic.APITimeoutError as exc:
            logger.error("LLM timeout — model=%s", self._model)
            raise RuntimeError("Timeout al invocar el LLM — reintentá más tarde") from exc
        except anthropic.APIStatusError as exc:
            logger.error("LLM API error — status=%s message=%s", exc.status_code, exc.message)
            raise RuntimeError(f"Error del servicio LLM ({exc.status_code})") from exc
        except anthropic.APIError as exc:
            logger.error("LLM API error inesperado: %s", exc)
            raise RuntimeError("Error inesperado al invocar el LLM") from exc

        texto = respuesta.content[0].text
        logger.debug("LLM response — chars=%d", len(texto))
        return texto
