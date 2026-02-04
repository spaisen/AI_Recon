"""
HTTP/HTTPS probing for live hosts
"""

from typing import List
from rich.console import Console

from ..config import ReconConfig
from ..models import ActiveHost, Fingerprint
from ..storage import Storage
from ..tooling import ToolRunner

console = Console()


class HostProber:
    """Probes hosts for HTTP/HTTPS availability"""
    
    def __init__(
        self,
        config: ReconConfig,
        storage: Storage
    ):
        """
        Initialize host prober
        
        Args:
            config: Recon configuration
            storage: Storage handler
        """
        self.config = config
        self.storage = storage
        self.runner = ToolRunner()
    
    def probe(self, subdomains: List[str]) -> List[ActiveHost]:
        """
        Probe subdomains for active HTTP/HTTPS services
        
        Args:
            subdomains: List of subdomains to probe
            
        Returns:
            List of active hosts
        """
        console.log(f"[bold cyan]Probing {len(subdomains)} hosts...")
        
        if not subdomains:
            return []
        
        # Use httpx to probe
        hosts = self.runner.run_httpx(
            subdomains,
            threads=self.config.concurrency,
            timeout=self.config.http_timeout
        )
        
        console.log(f"[green]Found {len(hosts)} active hosts")
        
        # Save active hosts
        self.storage.write_jsonl("baseline/active_hosts.jsonl", hosts)
        
        # Extract and save fingerprints
        fingerprints = self._extract_fingerprints(hosts)
        self.storage.write_jsonl("baseline/fingerprints.jsonl", fingerprints)
        
        return hosts
    
    def _extract_fingerprints(self, hosts: List[ActiveHost]) -> List[Fingerprint]:
        """
        Extract technology fingerprints from hosts
        
        Args:
            hosts: List of active hosts
            
        Returns:
            List of fingerprints
        """
        fingerprints = []
        
        for host in hosts:
            fp = Fingerprint(
                host=host.host,
                technologies=host.tech,
                webserver=host.webserver,
                title=host.title
            )
            fingerprints.append(fp)
        
        return fingerprints
    
    def get_base_urls(self, hosts: List[ActiveHost]) -> List[str]:
        """
        Extract base URLs from active hosts for endpoint enumeration
        
        Args:
            hosts: List of active hosts
            
        Returns:
            List of base URLs
        """
        base_urls = []
        
        for host in hosts:
            # Construct base URL
            if host.url:
                base_urls.append(host.url)
            else:
                base_url = f"{host.scheme}://{host.host}"
                if host.port not in [80, 443]:
                    base_url += f":{host.port}"
                base_urls.append(base_url)
        
        return list(set(base_urls))
