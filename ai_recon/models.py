"""
Pydantic models for AI_Recon data structures
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class ActiveHost(BaseModel):
    """Represents a live HTTP/HTTPS host"""
    url: str
    status_code: Optional[int] = None
    title: Optional[str] = None
    webserver: Optional[str] = None
    tech: List[str] = Field(default_factory=list)
    content_type: Optional[str] = None
    content_length: Optional[int] = None
    scheme: str = "https"
    host: str
    port: int = 443

    @field_validator('tech', mode='before')
    @classmethod
    def parse_tech(cls, v):
        if isinstance(v, str):
            return [t.strip() for t in v.split(',') if t.strip()]
        return v or []


class Endpoint(BaseModel):
    """Represents a discovered endpoint/URL"""
    url: str
    source: str  # katana, gau, waybackurls, llm
    method: str = "GET"
    status_code: Optional[int] = None
    base_host: Optional[str] = None


class Fingerprint(BaseModel):
    """Technology fingerprint from a host"""
    host: str
    technologies: List[str] = Field(default_factory=list)
    webserver: Optional[str] = None
    title: Optional[str] = None


class LLMCandidate(BaseModel):
    """LLM-suggested subdomain or endpoint"""
    item: str
    type: str  # 'subdomain' or 'endpoint'
    rationale: Optional[str] = None
    frequency: int = 1  # how many passes suggested it


class LLMResponse(BaseModel):
    """Expected JSON structure from Ollama"""
    subdomains: List[str] = Field(default_factory=list)
    endpoints: List[str] = Field(default_factory=list)
    rationale: List[Dict[str, str]] = Field(default_factory=list)


class ValidationResult(BaseModel):
    """Result of validating an LLM candidate"""
    candidate: str
    type: str  # 'subdomain' or 'endpoint'
    is_valid: bool
    status_code: Optional[int] = None
    title: Optional[str] = None
    error: Optional[str] = None
    validated_at: datetime = Field(default_factory=datetime.now)


class RunMetrics(BaseModel):
    """Metrics for a reconnaissance run"""
    domain: str
    start_time: datetime
    end_time: Optional[datetime] = None
    
    # Baseline counts
    baseline_subdomains: int = 0
    baseline_active_hosts: int = 0
    baseline_endpoints: int = 0
    
    # LLM counts
    llm_suggested_subdomains: int = 0
    llm_suggested_endpoints: int = 0
    
    # Validation counts
    validated_subdomains: int = 0
    validated_endpoints: int = 0
    
    # New discoveries (not in baseline)
    new_valid_subdomains: int = 0
    new_valid_endpoints: int = 0
    
    # Efficiency metrics
    precision: float = 0.0  # validated / suggested
    probes_per_valid: float = 0.0
    
    # Tool info
    tools_used: List[str] = Field(default_factory=list)
    ollama_model: str = "llama3.2:3b"


class ReconSummary(BaseModel):
    """Summary of baseline recon for LLM context"""
    domain: str
    
    # Subdomain patterns
    subdomain_labels: Dict[str, int] = Field(default_factory=dict)  # label -> count
    total_subdomains: int = 0
    
    # Host information
    observed_ports: List[int] = Field(default_factory=list)
    observed_schemes: List[str] = Field(default_factory=list)
    
    # Technology fingerprints
    common_tech: Dict[str, int] = Field(default_factory=dict)  # tech -> count
    common_webservers: Dict[str, int] = Field(default_factory=dict)
    common_titles: List[str] = Field(default_factory=list)
    
    # Endpoint patterns
    endpoint_path_prefixes: Dict[str, int] = Field(default_factory=dict)  # prefix -> count
    api_versions_seen: List[str] = Field(default_factory=list)
    common_extensions: Dict[str, int] = Field(default_factory=dict)
    
    # Statistics
    total_active_hosts: int = 0
    total_endpoints: int = 0
