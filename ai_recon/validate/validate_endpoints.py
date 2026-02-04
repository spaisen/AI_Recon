"""
Validation of LLM-suggested endpoints
"""

import asyncio
import httpx
from typing import List, Set
from urllib.parse import urlparse, urljoin
from rich.console import Console

from ..config import ReconConfig
from ..models import LLMCandidate, ValidationResult, ActiveHost
from ..storage import Storage
from ..utils import get_base_url

console = Console()


class EndpointValidator:
    """Validates LLM-suggested endpoints"""
    
    def __init__(
        self,
        config: ReconConfig,
        storage: Storage
    ):
        """
        Initialize endpoint validator
        
        Args:
            config: Recon configuration
            storage: Storage handler
        """
        self.config = config
        self.storage = storage
    
    def validate(
        self,
        candidates: List[LLMCandidate],
        active_hosts: List[ActiveHost]
    ) -> List[ValidationResult]:
        """
        Validate endpoint candidates against active hosts
        
        Args:
            candidates: List of endpoint candidates
            active_hosts: List of active hosts to test endpoints on
            
        Returns:
            List of validation results
        """
        console.log(f"[bold cyan]Validating {len(candidates)} endpoint candidates on {len(active_hosts)} hosts...")
        
        if not candidates or not active_hosts:
            return []
        
        # Extract base URLs from active hosts
        base_urls = self._extract_base_urls(active_hosts)
        
        # Build full endpoint URLs to test
        test_urls = self._build_test_urls(candidates, base_urls)
        
        console.log(f"[cyan]Testing {len(test_urls)} endpoint combinations...")
        
        # Validate endpoints asynchronously
        results = asyncio.run(self._validate_async(test_urls))
        
        # Save results
        self.storage.write_jsonl("validated/validated_endpoints.jsonl", results)
        
        console.log(f"[green]Validated {sum(1 for v in results if v.is_valid)} endpoints")
        
        return results
    
    def _extract_base_urls(self, hosts: List[ActiveHost]) -> List[str]:
        """Extract unique base URLs from active hosts"""
        base_urls = set()
        
        for host in hosts:
            if host.url:
                base_urls.add(get_base_url(host.url))
        
        return list(base_urls)
    
    def _build_test_urls(
        self,
        candidates: List[LLMCandidate],
        base_urls: List[str]
    ) -> List[tuple]:
        """
        Build test URLs from candidates and base URLs
        
        Args:
            candidates: Endpoint candidates
            base_urls: Base URLs to test on
            
        Returns:
            List of (candidate, full_url) tuples
        """
        test_urls = []
        
        for candidate in candidates:
            # Check if candidate is already a full URL
            if candidate.item.startswith('http://') or candidate.item.startswith('https://'):
                test_urls.append((candidate.item, candidate.item))
            else:
                # It's a path - combine with each base URL
                path = candidate.item if candidate.item.startswith('/') else '/' + candidate.item
                
                for base_url in base_urls:
                    full_url = urljoin(base_url, path)
                    test_urls.append((candidate.item, full_url))
        
        return test_urls
    
    async def _validate_async(self, test_urls: List[tuple]) -> List[ValidationResult]:
        """
        Validate endpoints asynchronously
        
        Args:
            test_urls: List of (candidate, full_url) tuples
            
        Returns:
            List of validation results
        """
        results = []
        
        # Create semaphore for rate limiting
        semaphore = asyncio.Semaphore(self.config.concurrency)
        
        async def check_url(candidate: str, url: str) -> ValidationResult:
            async with semaphore:
                try:
                    async with httpx.AsyncClient(
                        timeout=self.config.http_timeout,
                        follow_redirects=True,
                        verify=False
                    ) as client:
                        response = await client.get(url)
                        
                        # Consider 2xx and 3xx as valid
                        is_valid = 200 <= response.status_code < 400
                        
                        return ValidationResult(
                            candidate=candidate,
                            type='endpoint',
                            is_valid=is_valid,
                            status_code=response.status_code
                        )
                
                except httpx.TimeoutException:
                    return ValidationResult(
                        candidate=candidate,
                        type='endpoint',
                        is_valid=False,
                        error="Timeout"
                    )
                except Exception as e:
                    return ValidationResult(
                        candidate=candidate,
                        type='endpoint',
                        is_valid=False,
                        error=str(e)[:100]
                    )
        
        # Run all validations
        tasks = [check_url(candidate, url) for candidate, url in test_urls]
        results = await asyncio.gather(*tasks)
        
        # Deduplicate - keep best result for each candidate
        unique_results = {}
        for result in results:
            if result.candidate not in unique_results:
                unique_results[result.candidate] = result
            elif result.is_valid and not unique_results[result.candidate].is_valid:
                # Replace with valid result if we have one
                unique_results[result.candidate] = result
        
        return list(unique_results.values())
