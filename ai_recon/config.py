"""
Configuration management for AI_Recon
"""

import os
from typing import List, Optional
from pathlib import Path
from pydantic import BaseModel, Field, field_validator
import orjson


class ReconConfig(BaseModel):
    """Configuration for a reconnaissance run"""
    
    # Target
    domain: str
    
    # Run directory
    run_dir: Path
    
    # Tools to use
    tools: List[str] = Field(default_factory=lambda: [
        "subfinder", "amass", "httpx", "katana", "gau", "waybackurls"
    ])
    
    # Ollama settings
    ollama_url: str = "http://172.24.64.1:11434"
    ollama_model: str = "llama3.2:3b"
    
    # LLM generation settings
    multi_pass: int = 3
    temperature: float = 0.3
    max_subdomains: int = 250
    max_endpoints: int = 250
    
    # Network settings
    concurrency: int = 60
    rps: int = 10
    http_timeout: int = 10
    dns_timeout: int = 5
    
    # Pipeline flags
    baseline_only: bool = False
    llm_disable: bool = False
    
    @field_validator('domain')
    @classmethod
    def validate_domain(cls, v):
        """Ensure domain is clean"""
        v = v.lower().strip()
        # Remove protocol if present
        if '://' in v:
            v = v.split('://', 1)[1]
        # Remove path if present
        if '/' in v:
            v = v.split('/')[0]
        # Remove port if present
        if ':' in v and not v.count(':') > 1:  # not IPv6
            v = v.split(':')[0]
        return v
    
    @field_validator('run_dir', mode='before')
    @classmethod
    def ensure_path(cls, v):
        """Convert string to Path"""
        return Path(v) if not isinstance(v, Path) else v
    
    def save(self, path: Path):
        """Save config to JSON"""
        with open(path, 'wb') as f:
            f.write(orjson.dumps(
                self.model_dump(mode='json'),
                option=orjson.OPT_INDENT_2
            ))
    
    @classmethod
    def load(cls, path: Path) -> 'ReconConfig':
        """Load config from JSON"""
        with open(path, 'rb') as f:
            data = orjson.loads(f.read())
        return cls(**data)
    
    def get_temp_schedule(self) -> List[float]:
        """Get temperature schedule for multi-pass"""
        base = self.temperature
        return [base + (i * 0.05) for i in range(self.multi_pass)]


def detect_ollama_url() -> str:
    """
    Detect Ollama URL - first check environment, then default
    """
    env_url = os.environ.get('OLLAMA_URL')
    if env_url:
        return env_url
    
    # Try to detect Windows host IP from WSL
    try:
        with open('/etc/resolv.conf', 'r') as f:
            for line in f:
                if line.startswith('nameserver'):
                    ip = line.split()[1]
                    return f"http://{ip}:11434"
    except Exception:
        pass
    
    # Default fallback
    return "http://172.24.64.1:11434"


def auto_detect_tools() -> List[str]:
    """
    Auto-detect which recon tools are installed
    """
    tools_to_check = [
        "subfinder", "amass", "httpx", "katana", 
        "gau", "waybackurls", "dnsx", "naabu"
    ]
    
    available = []
    for tool in tools_to_check:
        if os.system(f"which {tool} > /dev/null 2>&1") == 0:
            available.append(tool)
    
    return available
