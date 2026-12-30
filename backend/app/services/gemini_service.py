import json
import time
from typing import Any, Dict, List, Optional, Tuple
from google import genai
from google.genai import types
from app.core.config import get_settings
from app.services.token_service import estimate_tokens


def _is_non_retryable_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(code in msg for code in ["401", "403", "400", "invalid_argument", "unauthenticated", "permission_denied"])


class GeminiService:
    def __init__(self):
        self.settings = get_settings()
        self._client: Optional[genai.Client] = None
        if self.settings.gemini_api_key and not self.settings.gemini_api_key.startswith("your_"):
            self._client = genai.Client(api_key=self.settings.gemini_api_key)
        self.last_model_used: str = self.settings.gemini_primary_model
        self.fallback_used: bool = False

    @property
    def is_configured(self) -> bool:
        return self._client is not None

    def embed_text(self, text: str) -> Optional[List[float]]:
        if not self._client:
            return None
        for attempt in range(3):
            try:
                res = self._client.models.embed_content(
                    model=self.settings.gemini_embedding_model,
                    contents=text,
                )
                if res.embeddings and len(res.embeddings) > 0:
                    return list(res.embeddings[0].values)
                return None
            except Exception:
                if attempt == 2:
                    return None
                time.sleep(0.5 * (attempt + 1))
        return None

    def _call_with_fallback(
        self,
        contents: str,
        config: types.GenerateContentConfig,
    ) -> Tuple[Any, str, bool]:
        primary = self.settings.gemini_primary_model or self.settings.gemini_chat_model
        fallback = self.settings.gemini_fallback_model

        last_err: Optional[Exception] = None
        for attempt in range(2):
            try:
                res = self._client.models.generate_content(
                    model=primary,
                    contents=contents,
                    config=config,
                )
                return res, primary, False
            except Exception as exc:
                last_err = exc
                if _is_non_retryable_error(exc):
                    raise
                time.sleep(0.5 * (attempt + 1))

        if fallback and fallback != primary:
            res = self._client.models.generate_content(
                model=fallback,
                contents=contents,
                config=config,
            )
            return res, fallback, True

        raise RuntimeError(f"Gemini generation failed: {last_err}")

    def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
    ) -> Tuple[str, int, int, bool, int]:
        """
        Returns: (text, input_tokens, output_tokens, is_estimated, duration_ms)
        """
        start = time.perf_counter()
        if not self._client:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return (
                "Gemini API is not configured. Please set `GEMINI_API_KEY` in the backend `.env` file to enable live AI responses.",
                estimate_tokens(prompt),
                20,
                True,
                duration_ms,
            )

        config = types.GenerateContentConfig(
            temperature=temperature,
            system_instruction=system_instruction,
        )
        response, model_used, used_fb = self._call_with_fallback(prompt, config)
        self.last_model_used = model_used
        self.fallback_used = used_fb

        duration_ms = int((time.perf_counter() - start) * 1000)
        text = response.text or ""
        usage = getattr(response, "usage_metadata", None)
        if usage and getattr(usage, "prompt_token_count", None) is not None:
            in_tok = int(usage.prompt_token_count or 0)
            out_tok = int(usage.candidates_token_count or 0)
            is_est = False
        else:
            in_tok = estimate_tokens(prompt)
            out_tok = estimate_tokens(text)
            is_est = True
        return text, in_tok, out_tok, is_est, duration_ms

    def generate_json(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], int, int, bool, int]:
        start = time.perf_counter()
        if not self._client:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return {}, estimate_tokens(prompt), 0, True, duration_ms

        config = types.GenerateContentConfig(
            temperature=0.1,
            system_instruction=system_instruction,
            response_mime_type="application/json",
        )
        response, model_used, used_fb = self._call_with_fallback(prompt, config)
        self.last_model_used = model_used
        self.fallback_used = used_fb

        duration_ms = int((time.perf_counter() - start) * 1000)
        raw = response.text or "{}"
        parsed = json.loads(raw)
        usage = getattr(response, "usage_metadata", None)
        if usage and getattr(usage, "prompt_token_count", None) is not None:
            in_tok = int(usage.prompt_token_count or 0)
            out_tok = int(usage.candidates_token_count or 0)
            is_est = False
        else:
            in_tok = estimate_tokens(prompt)
            out_tok = estimate_tokens(raw)
            is_est = True
        return parsed, in_tok, out_tok, is_est, duration_ms
