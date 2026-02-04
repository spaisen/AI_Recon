"""
Scope validation to ensure we only target approved domains
"""

import re
from typing import List, Set
from urllib.parse import urlparse
import tldextract


class ScopeValidator:
    """Validates that assets are within approved scope"""
    
    def __init__(self, root_domains: List[str]):
        """
        Initialize with root domains
        
        Args:
            root_domains: List of approved root domains (e.g., ['example.com'])
        """
        self.root_domains = [d.lower().strip() for d in root_domains]
        self._compiled_patterns = [
            re.compile(rf"(?:^|\.)({re.escape(domain)})$")
            for domain in self.root_domains
        ]
    
    def is_subdomain_in_scope(self, subdomain: str) -> bool:
        """
        Check if a subdomain is within scope
        
        Args:
            subdomain: Subdomain to check (e.g., 'api.example.com')
            
        Returns:
            True if in scope, False otherwise
        """
        subdomain = subdomain.lower().strip()
        
        # Remove protocol if present
        if '://' in subdomain:
            subdomain = urlparse(subdomain).netloc or subdomain
        
        # Remove port if present
        if ':' in subdomain:
            subdomain = subdomain.split(':')[0]
        
        # Check if it matches any root domain
        for pattern in self._compiled_patterns:
            if pattern.search(subdomain):
                return True
        
        return False
    
    def is_url_in_scope(self, url: str) -> bool:
        """
        Check if a URL is within scope
        
        Args:
            url: URL to check
            
        Returns:
            True if in scope, False otherwise
        """
        try:
            parsed = urlparse(url)
            hostname = parsed.netloc or parsed.path.split('/')[0]
            
            # Remove port
            if ':' in hostname:
                hostname = hostname.split(':')[0]
            
            return self.is_subdomain_in_scope(hostname)
        except Exception:
            return False
    
    def filter_subdomains(self, subdomains: List[str]) -> List[str]:
        """
        Filter a list of subdomains to only in-scope ones
        
        Args:
            subdomains: List of subdomains to filter
            
        Returns:
            Filtered list of in-scope subdomains
        """
        return [s for s in subdomains if self.is_subdomain_in_scope(s)]
    
    def filter_urls(self, urls: List[str]) -> List[str]:
        """
        Filter a list of URLs to only in-scope ones
        
        Args:
            urls: List of URLs to filter
            
        Returns:
            Filtered list of in-scope URLs
        """
        return [u for u in urls if self.is_url_in_scope(u)]
    
    def extract_root_domain(self, hostname: str) -> str:
        """
        Extract the root domain from a hostname
        
        Args:
            hostname: Hostname to extract from
            
        Returns:
            Root domain (e.g., 'example.com' from 'api.staging.example.com')
        """
        ext = tldextract.extract(hostname)
        return f"{ext.domain}.{ext.suffix}"
    
    def get_subdomain_labels(self, subdomain: str) -> List[str]:
        """
        Extract subdomain labels from a full subdomain
        
        Args:
            subdomain: Full subdomain (e.g., 'api.staging.example.com')
            
        Returns:
            List of labels (e.g., ['api', 'staging'])
        """
        ext = tldextract.extract(subdomain)
        if ext.subdomain:
            return ext.subdomain.split('.')
        return []
    
    def deduplicate_subdomains(self, subdomains: List[str]) -> List[str]:
        """
        Deduplicate and normalize subdomains
        
        Args:
            subdomains: List of subdomains
            
        Returns:
            Deduplicated list
        """
        seen: Set[str] = set()
        result = []
        
        for sub in subdomains:
            normalized = sub.lower().strip()
            if normalized and normalized not in seen:
                seen.add(normalized)
                result.append(normalized)
        
        return sorted(result)
