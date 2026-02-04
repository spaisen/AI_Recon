"""
Subdomain enumeration using multiple tools
"""

from typing import List, Set
from rich.console import Console

from ..config import ReconConfig
from ..scope import ScopeValidator
from ..storage import Storage
from ..tooling import ToolRunner

console = Console()


class SubdomainEnumerator:
    """Enumerates subdomains using multiple tools"""
    
    def __init__(
        self,
        config: ReconConfig,
        scope: ScopeValidator,
        storage: Storage
    ):
        """
        Initialize subdomain enumerator
        
        Args:
            config: Recon configuration
            scope: Scope validator
            storage: Storage handler
        """
        self.config = config
        self.scope = scope
        self.storage = storage
        self.runner = ToolRunner()
    
    def enumerate(self) -> List[str]:
        """
        Run subdomain enumeration
        
        Returns:
            List of unique, in-scope subdomains
        """
        console.log("[bold cyan]Starting subdomain enumeration...")
        
        all_subdomains: Set[str] = set()
        
        # Run subfinder if available
        if "subfinder" in self.config.tools:
            try:
                subs = self.runner.run_subfinder(self.config.domain)
                all_subdomains.update(subs)
            except Exception as e:
                console.log(f"[red]subfinder failed: {e}")
        
        # Run amass if available
        if "amass" in self.config.tools:
            try:
                subs = self.runner.run_amass(self.config.domain)
                all_subdomains.update(subs)
            except Exception as e:
                console.log(f"[red]amass failed: {e}")
        
        # Convert to list and deduplicate
        subdomain_list = list(all_subdomains)
        
        # Filter to scope
        in_scope = self.scope.filter_subdomains(subdomain_list)
        
        # Deduplicate and normalize
        final = self.scope.deduplicate_subdomains(in_scope)
        
        console.log(f"[green]Found {len(final)} unique in-scope subdomains")
        
        # Save results
        self.storage.write_lines("baseline/subdomains.txt", final)
        
        return final
