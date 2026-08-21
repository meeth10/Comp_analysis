from abc import ABC, abstractmethod
import requests

class LLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str) -> str: ...

class OllamaProvider(LLMProvider):
    def __init__(self, model="llama3.1", host="http://localhost:11434"):
        self.model=model; self.host=host
    def generate(self, prompt: str) -> str:
        r=requests.post(f"{self.host}/api/generate", json={"model": self.model, "prompt": prompt, "stream": False}, timeout=60)
        r.raise_for_status(); return r.json().get("response", "")

class CloudLLMProvider(LLMProvider):
    def __init__(self, endpoint: str, api_key: str, model: str):
        self.endpoint=endpoint; self.api_key=api_key; self.model=model
    def generate(self, prompt: str) -> str:
        r=requests.post(self.endpoint, headers={"Authorization": f"Bearer {self.api_key}"}, json={"model": self.model, "messages": [{"role":"user","content":prompt}]}, timeout=60)
        r.raise_for_status(); return r.json()["choices"][0]["message"]["content"]
