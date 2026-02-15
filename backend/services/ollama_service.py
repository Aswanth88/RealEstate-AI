"""
Ollama LLM service — async calls to local Ollama server
"""
import json
import httpx
from typing import List, Optional, Dict, Any
from loguru import logger
from config import settings


class OllamaService:
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        self.main_model = settings.OLLAMA_MAIN_MODEL
        self.fast_model = settings.OLLAMA_FAST_MODEL
        self.embed_model = settings.OLLAMA_EMBED_MODEL

    async def generate(
        self,
        prompt: str,
        model: str = None,
        system: str = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        json_mode: bool = False,
    ) -> str:
        model = model or self.main_model
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        if system:
            payload["system"] = system
        if json_mode:
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                logger.debug(f"Ollama generate request: {self.base_url}/api/generate with model={model}")
                resp = await client.post(f"{self.base_url}/api/generate", json=payload)
                resp.raise_for_status()
                result = resp.json().get("response", "")
                logger.debug(f"Ollama generate response received: {result[:100]}...")
                return result
        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama HTTP error ({self.base_url}/api/generate): {e.response.status_code} - {e.response.text}")
            return ""
        except Exception as e:
            logger.error(f"Ollama generate error ({self.base_url}): {e}")
            return ""

    async def chat(
        self,
        messages: list,
        model: str = None,
        system: str = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        json_mode: bool = False,
    ) -> str:
        model = model or self.main_model
        ollama_messages = []
        if system:
            ollama_messages.append({"role": "system", "content": system})
        ollama_messages.extend(messages)

        payload = {
            "model": model,
            "messages": ollama_messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if json_mode:
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                logger.debug(f"Ollama chat request: {self.base_url}/api/chat with model={model}")
                resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                result = resp.json().get("message", {}).get("content", "")
                logger.debug(f"Ollama chat response received: {result[:100]}...")
                return result
        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama HTTP error ({self.base_url}/api/chat): {e.response.status_code} - {e.response.text}")
            # Fallback to /api/generate if /api/chat doesn't work
            logger.info("Attempting fallback to /api/generate endpoint")
            return await self._chat_fallback(messages, model, system, temperature, max_tokens, json_mode)
        except Exception as e:
            logger.error(f"Ollama chat error: {e}")
            return ""

    async def _chat_fallback(self, messages, model, system, temperature, max_tokens, json_mode):
        """Fallback to using /api/generate when /api/chat fails"""
        # Convert chat messages to a single prompt
        prompt_parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            prompt_parts.append(f"{role.capitalize()}: {content}")
        
        prompt = "\n".join(prompt_parts)
        
        return await self.generate(
            prompt=prompt,
            model=model,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=json_mode
        )

    async def embed(self, text: str) -> List[float]:
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": self.embed_model, "prompt": text},
                )
                resp.raise_for_status()
                return resp.json().get("embedding", [])
        except Exception as e:
            logger.warning(f"Embed error, returning zeros: {e}")
            return [0.0] * 768  # fallback zero vector

    async def generate_json(self, prompt: str, system: str = None, model: str = None) -> Dict:
        model = model or self.fast_model
        raw = await self.generate(prompt, model=model, system=system, json_mode=True, temperature=0.3)
        if not raw:
            return {}
        try:
            raw = raw.strip()
            if raw.startswith("```"):
                lines = raw.split("\n")
                raw = "\n".join(lines[1:])
                raw = raw.rsplit("```", 1)[0]
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning(f"JSON parse failed: {raw[:200]}")
            return {}

    async def check_health(self) -> bool:
        """Try multiple addresses to find Ollama"""
        urls = [
            self.base_url,
            "http://127.0.0.1:11434",
            "http://localhost:11434",
            "http://0.0.0.0:11434",
        ]
        for url in urls:
            try:
                async with httpx.AsyncClient(timeout=3.0) as client:
                    resp = await client.get(f"{url}/api/tags")
                    if resp.status_code == 200:
                        if url != self.base_url:
                            logger.info(f"Ollama found at {url}, updating base_url")
                            self.base_url = url
                        models = [m["name"] for m in resp.json().get("models", [])]
                        logger.info(f"Ollama online at {url}. Models: {models}")
                        return True
            except Exception:
                continue
        logger.warning("Ollama not reachable at any address")
        return False

    async def list_models(self) -> list:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return [m["name"] for m in resp.json().get("models", [])]
        except Exception:
            return []


# Singleton
ollama = OllamaService()