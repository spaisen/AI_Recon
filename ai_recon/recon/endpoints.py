"""
Endpoint/URL enumeration using multiple tools
"""

from typing import List, Set
from rich.console import Console

from ..config import ReconConfig
from ..scope import ScopeValidator
from ..models import Endpoint
from ..storage import Storage
from ..tooling import ToolRunner
from ..utils import normalize_url, get_base_url

console = Console()


class EndpointEnumerator:
    """Enumerates endpoints/URLs using multiple tools"""
    
    def __init__(
        self,
        config: ReconConfig,
        scope: ScopeValidator,
        storage: Storage
    ):
        """
        Initialize endpoint enumerator
        
        Args:
            config: Recon configuration
            scope: Scope validator
            storage: Storage handler
        """
        self.config = config
        self.scope = scope
        self.storage = storage
        self.runner = ToolRunner()
    
    def enumerate(self, base_urls: List[str]) -> List[Endpoint]:
        """
        Run endpoint enumeration
        
        Args:
            base_urls: List of base URLs to enumerate from
            
        Returns:
            List of unique endpoints
        """
        console.log(f"[bold cyan]Starting endpoint enumeration from {len(base_urls)} base URLs...")
        
        all_urls: Set[str] = set()
        
        # Run katana if available
        if "katana" in self.config.tools and base_urls:
            try:
                urls = self.runner.run_katana(base_urls, depth=2)
                all_urls.update(urls)
            except Exception as e:
                console.log(f"[red]katana failed: {e}")
        
        # Run gau if available
        if "gau" in self.config.tools:
            try:
                urls = self.runner.run_gau(self.config.domain)
                all_urls.update(urls)
            except Exception as e:
                console.log(f"[red]gau failed: {e}")
        
        # Run waybackurls if available
        if "waybackurls" in self.config.tools:
            try:
                urls = self.runner.run_waybackurls(self.config.domain)
                all_urls.update(urls)
            except Exception as e:
                console.log(f"[red]waybackurls failed: {e}")
        
        # Filter to scope
        in_scope_urls = self.scope.filter_urls(list(all_urls))
        
        # Normalize and deduplicate
        normalized = self._normalize_and_deduplicate(in_scope_urls)
        
        # Convert to Endpoint objects
        endpoints = []
        for url in normalized:
            endpoint = Endpoint(
                url=url,
                source="baseline",
                base_host=get_base_url(url)
            )
            endpoints.append(endpoint)
        
        console.log(f"[green]Found {len(endpoints)} unique in-scope endpoints")
        
        # Save results
        self.storage.write_jsonl("baseline/endpoints.jsonl", endpoints)
        
        return endpoints
    
    def _normalize_and_deduplicate(self, urls: List[str]) -> List[str]:
        """
        Normalize and deduplicate URLs
        
        Args:
            urls: List of URLs
            
        Returns:
            Deduplicated list of normalized URLs
        """
        seen: Set[str] = set()
        result = []
        
        for url in urls:
            normalized = normalize_url(url)
            if normalized and normalized not in seen:
                seen.add(normalized)
                result.append(normalized)
        
        return sorted(result)
