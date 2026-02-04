"""
Ollama API client for LLM interactions
"""

import httpx
from typing import Dict, Any, Optional
from rich.console import Console
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

console = Console()


class OllamaClient:
    """Client for interacting with Ollama API"""
    
    def __init__(
        self,
        base_url: str = "http://172.24.64.1:11434",
        model: str = "llama3.2:3b",
        timeout: int = 300
    ):
        """
        Initialize Ollama client
        
        Args:
            base_url: Ollama API base URL
            model: Model name to use
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.timeout = timeout
        
        # Test connection
        self._test_connection()
    
    def _test_connection(self):
        """Test connection to Ollama"""
        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                console.log(f"[green]Connected to Ollama at {self.base_url}")
        except Exception as e:
            console.log(f"[yellow]Warning: Could not connect to Ollama: {e}")
            console.log("[yellow]Make sure Ollama is running and accessible from WSL")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(httpx.HTTPError)
    )
    def generate(
        self,
        prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 800,
        system: Optional[str] = None
    ) -> str:
        """
        Generate text using Ollama
        
        Args:
            prompt: User prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            system: Optional system prompt
            
        Returns:
            Generated text
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        if system:
            payload["system"] = system
        
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                f"{self.base_url}/api/generate",
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get("response", "")
    
    def list_models(self) -> list:
        """
        List available models
        
        Returns:
            List of model names
        """
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                
                data = response.json()
                models = [m["name"] for m in data.get("models", [])]
                return models
        except Exception as e:
            console.log(f"[red]Failed to list models: {e}")
            return []
    
    def check_model_exists(self, model: str) -> bool:
        """
        Check if a model exists
        
        Args:
            model: Model name
            
        Returns:
            True if model exists
        """
        models = self.list_models()
        return model in models
