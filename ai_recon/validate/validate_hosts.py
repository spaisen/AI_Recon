"""
Validation of LLM-suggested subdomains
"""

import asyncio
import dns.resolver
from typing import List
from rich.console import Console

from ..config import ReconConfig
from ..models import LLMCandidate, ValidationResult, ActiveHost
from ..storage import Storage
from ..tooling import ToolRunner

console = Console()


class HostValidator:
    """Validates LLM-suggested subdomains"""
    
    def __init__(
        self,
        config: ReconConfig,
        storage: Storage
    ):
        """
        Initialize host validator
        
        Args:
            config: Recon configuration
            storage: Storage handler
        """
        self.config = config
        self.storage = storage
        self.runner = ToolRunner()
        self.resolver = dns.resolver.Resolver()
        self.resolver.timeout = config.dns_timeout
        self.resolver.lifetime = config.dns_timeout
    
    def validate(self, candidates: List[LLMCandidate]) -> List[ValidationResult]:
        """
        Validate subdomain candidates
        
        Args:
            candidates: List of subdomain candidates
            
        Returns:
            List of validation results
        """
        console.log(f"[bold cyan]Validating {len(candidates)} subdomain candidates...")
        
        if not candidates:
            return []
        
        # Step 1: DNS resolution
        resolved = self._resolve_dns(candidates)
        console.log(f"[green]DNS resolved {len(resolved)} candidates")
        
        if not resolved:
            return []
        
        # Step 2: HTTP probing
        validated = self._probe_http(resolved)
        
        # Save results
        self.storage.write_jsonl("validated/validated_hosts.jsonl", validated)
        
        console.log(f"[green]Validated {sum(1 for v in validated if v.is_valid)} hosts")
        
        return validated
    
    def _resolve_dns(self, candidates: List[LLMCandidate]) -> List[str]:
        """
        Resolve DNS for candidates
        
        Args:
            candidates: Subdomain candidates
            
        Returns:
            List of resolvable subdomains
        """
        resolved = []
        
        for candidate in candidates:
            try:
                # Try to resolve A record
                answers = self.resolver.resolve(candidate.item, 'A')
                if answers:
                    resolved.append(candidate.item)
            except Exception:
                # DNS resolution failed - subdomain doesn't exist
                pass
        
        return resolved
    
    def _probe_http(self, subdomains: List[str]) -> List[ValidationResult]:
        """
        Probe subdomains with HTTP/HTTPS
        
        Args:
            subdomains: List of resolvable subdomains
            
        Returns:
            List of validation results
        """
        # Use httpx to probe
        hosts = self.runner.run_httpx(
            subdomains,
            threads=self.config.concurrency,
            timeout=self.config.http_timeout
        )
        
        # Create validation results
        results = []
        
        # Track which subdomains were found
        found_hosts = {host.host for host in hosts}
        
        for subdomain in subdomains:
            if subdomain in found_hosts:
                # Find the corresponding host
                host = next((h for h in hosts if h.host == subdomain), None)
                if host:
                    result = ValidationResult(
                        candidate=subdomain,
                        type='subdomain',
                        is_valid=True,
                        status_code=host.status_code,
                        title=host.title
                    )
                else:
                    result = ValidationResult(
                        candidate=subdomain,
                        type='subdomain',
                        is_valid=True
                    )
            else:
                result = ValidationResult(
                    candidate=subdomain,
                    type='subdomain',
                    is_valid=False,
                    error="No HTTP/HTTPS service"
                )
            
            results.append(result)
        
        return results
