"""
Fingerprint and pattern analysis for summary generation
"""

from typing import List, Dict
from collections import Counter
from rich.console import Console

from ..models import ActiveHost, Endpoint, ReconSummary, Fingerprint
from ..scope import ScopeValidator
from ..utils import (
    extract_path_prefix,
    extract_api_version,
    extract_file_extension,
    get_top_items,
    count_frequency
)

console = Console()


class FingerprintAnalyzer:
    """Analyzes reconnaissance data to build patterns summary"""
    
    def __init__(self, scope: ScopeValidator):
        """
        Initialize fingerprint analyzer
        
        Args:
            scope: Scope validator for extracting subdomain labels
        """
        self.scope = scope
    
    def build_summary(
        self,
        domain: str,
        subdomains: List[str],
        hosts: List[ActiveHost],
        endpoints: List[Endpoint]
    ) -> ReconSummary:
        """
        Build reconnaissance summary for LLM context
        
        Args:
            domain: Target domain
            subdomains: Discovered subdomains
            hosts: Active hosts
            endpoints: Discovered endpoints
            
        Returns:
            ReconSummary object
        """
        console.log("[bold cyan]Building reconnaissance summary...")
        
        summary = ReconSummary(domain=domain)
        
        # Analyze subdomains
        summary.subdomain_labels = self._analyze_subdomain_labels(subdomains)
        summary.total_subdomains = len(subdomains)
        
        # Analyze hosts
        summary.observed_ports = self._extract_ports(hosts)
        summary.observed_schemes = self._extract_schemes(hosts)
        summary.total_active_hosts = len(hosts)
        
        # Analyze technologies
        summary.common_tech = self._analyze_technologies(hosts)
        summary.common_webservers = self._analyze_webservers(hosts)
        summary.common_titles = self._extract_common_titles(hosts)
        
        # Analyze endpoints
        summary.endpoint_path_prefixes = self._analyze_path_prefixes(endpoints)
        summary.api_versions_seen = self._extract_api_versions(endpoints)
        summary.common_extensions = self._analyze_extensions(endpoints)
        summary.total_endpoints = len(endpoints)
        
        console.log("[green]Summary built successfully")
        
        return summary
    
    def _analyze_subdomain_labels(self, subdomains: List[str]) -> Dict[str, int]:
        """Extract and count subdomain labels"""
        all_labels = []
        
        for subdomain in subdomains:
            labels = self.scope.get_subdomain_labels(subdomain)
            all_labels.extend(labels)
        
        freq = count_frequency(all_labels)
        return get_top_items(freq, top_n=20)
    
    def _extract_ports(self, hosts: List[ActiveHost]) -> List[int]:
        """Extract unique ports from hosts"""
        ports = set(host.port for host in hosts if host.port)
        return sorted(ports)
    
    def _extract_schemes(self, hosts: List[ActiveHost]) -> List[str]:
        """Extract unique schemes from hosts"""
        schemes = set(host.scheme for host in hosts if host.scheme)
        return sorted(schemes)
    
    def _analyze_technologies(self, hosts: List[ActiveHost]) -> Dict[str, int]:
        """Analyze technology usage across hosts"""
        all_tech = []
        
        for host in hosts:
            all_tech.extend(host.tech)
        
        freq = count_frequency(all_tech)
        return get_top_items(freq, top_n=15)
    
    def _analyze_webservers(self, hosts: List[ActiveHost]) -> Dict[str, int]:
        """Analyze web server distribution"""
        servers = [
            host.webserver 
            for host in hosts 
            if host.webserver
        ]
        
        freq = count_frequency(servers)
        return get_top_items(freq, top_n=10)
    
    def _extract_common_titles(self, hosts: List[ActiveHost]) -> List[str]:
        """Extract common page titles"""
        titles = [
            host.title 
            for host in hosts 
            if host.title and len(host.title) < 100
        ]
        
        # Get most common titles
        counter = Counter(titles)
        common = [title for title, _ in counter.most_common(10)]
        
        return common
    
    def _analyze_path_prefixes(self, endpoints: List[Endpoint]) -> Dict[str, int]:
        """Analyze common path prefixes"""
        prefixes = []
        
        for endpoint in endpoints:
            prefix = extract_path_prefix(endpoint.url, max_depth=2)
            if prefix and prefix != '/':
                prefixes.append(prefix)
        
        freq = count_frequency(prefixes)
        return get_top_items(freq, top_n=20)
    
    def _extract_api_versions(self, endpoints: List[Endpoint]) -> List[str]:
        """Extract API versions seen in endpoints"""
        versions = set()
        
        for endpoint in endpoints:
            version = extract_api_version(endpoint.url)
            if version:
                versions.add(version)
        
        return sorted(versions)
    
    def _analyze_extensions(self, endpoints: List[Endpoint]) -> Dict[str, int]:
        """Analyze file extensions in endpoints"""
        extensions = []
        
        for endpoint in endpoints:
            ext = extract_file_extension(endpoint.url)
            if ext:
                extensions.append(ext)
        
        freq = count_frequency(extensions)
        return get_top_items(freq, top_n=15)
