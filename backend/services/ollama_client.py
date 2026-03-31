"""
Ollama LLM client for generating responses.
"""

import logging
import requests
from typing import Optional

from backend.config import settings

logger = logging.getLogger(__name__)


class OllamaClient:
    """HTTP client for the Ollama API."""

    def __init__(
        self,
        host: str = settings.OLLAMA_HOST,
        model: str = settings.OLLAMA_MODEL,
        timeout: int = settings.OLLAMA_TIMEOUT
    ):
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout

    def generate(
        self,
        prompt: str,
        temperature: float = settings.OLLAMA_TEMPERATURE,
        top_p: float = settings.OLLAMA_TOP_P,
    ) -> str:
        """
        Generate a response from Ollama.
        
        Args:
            prompt: The full prompt to send
            temperature: Sampling temperature
            top_p: Top-p sampling parameter
            
        Returns:
            Generated text response
        """
        url = f"{self.host}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
            }
        }

        try:
            logger.info(f"Sending prompt to Ollama ({self.model})")
            response = requests.post(
                url,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            generated_text = result.get("response", "")

            logger.info(f"Ollama response received ({len(generated_text)} chars)")
            return generated_text

        except requests.exceptions.ConnectionError:
            error_msg = (
                "Could not connect to Ollama. Please make sure Ollama is running. "
                f"Expected at: {self.host}"
            )
            logger.error(error_msg)
            return f"⚠️ {error_msg}"

        except requests.exceptions.Timeout:
            error_msg = f"Ollama request timed out after {self.timeout}s"
            logger.error(error_msg)
            return f"⚠️ {error_msg}"

        except requests.exceptions.HTTPError as e:
            error_msg = f"Ollama HTTP error: {e}"
            logger.error(error_msg)
            return f"⚠️ {error_msg}"

        except Exception as e:
            error_msg = f"Unexpected error communicating with Ollama: {e}"
            logger.error(error_msg)
            return f"⚠️ {error_msg}"

    def is_available(self) -> bool:
        """Check if Ollama is running and accessible."""
        try:
            response = requests.get(
                f"{self.host}/api/tags",
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list[str]:
        """List available models in Ollama."""
        try:
            response = requests.get(
                f"{self.host}/api/tags",
                timeout=5
            )
            response.raise_for_status()
            data = response.json()
            return [m["name"] for m in data.get("models", [])]
        except Exception as e:
            logger.error(f"Error listing Ollama models: {e}")
            return []


# Singleton instance
ollama_client = OllamaClient()
