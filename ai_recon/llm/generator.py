"""
LLM-based candidate generation with multi-pass strategy
"""

from typing import List, Dict
from collections import Counter
from rich.console import Console

from ..config import ReconConfig
from ..models import ReconSummary, LLMCandidate
from ..scope import ScopeValidator
from ..storage import Storage
from .ollama_client import OllamaClient
from .prompts import (
    SYSTEM_PROMPT,
    LLM_OUTPUT_SCHEMA,
    build_generation_prompt,
    build_fix_json_prompt
)
from .schema import SchemaValidator

console = Console()


class CandidateGenerator:
    """Generates asset candidates using LLM"""
    
    def __init__(
        self,
        config: ReconConfig,
        scope: ScopeValidator,
        storage: Storage
    ):
        """
        Initialize candidate generator
        
        Args:
            config: Recon configuration
            scope: Scope validator
            storage: Storage handler
        """
        self.config = config
        self.scope = scope
        self.storage = storage
        
        # Initialize Ollama client
        self.client = OllamaClient(
            base_url=config.ollama_url,
            model=config.ollama_model
        )
        
        self.validator = SchemaValidator()
    
    def generate(self, summary: ReconSummary) -> Dict[str, List[LLMCandidate]]:
        """
        Generate candidates using multi-pass strategy
        
        Args:
            summary: Reconnaissance summary
            
        Returns:
            Dict with 'subdomains' and 'endpoints' keys containing LLMCandidate lists
        """
        console.log(f"[bold cyan]Generating candidates with {self.config.multi_pass} passes...")
        
        all_subdomains = []
        all_endpoints = []
        
        # Get temperature schedule
        temp_schedule = self.config.get_temp_schedule()
        
        # Run multiple passes
        for pass_num in range(self.config.multi_pass):
            temperature = temp_schedule[pass_num]
            
            console.log(f"[cyan]Pass {pass_num + 1}/{self.config.multi_pass} (temp={temperature:.2f})...")
            
            try:
                response = self._generate_single_pass(
                    summary,
                    temperature
                )
                
                if response:
                    all_subdomains.extend(response.subdomains)
                    all_endpoints.extend(response.endpoints)
                    console.log(f"[green]Pass {pass_num + 1} generated {len(response.subdomains)} subdomains, {len(response.endpoints)} endpoints")
                else:
                    console.log(f"[yellow]Pass {pass_num + 1} failed to generate valid output")
            
            except Exception as e:
                console.log(f"[red]Pass {pass_num + 1} failed: {e}")
                continue
        
        # Merge and deduplicate with frequency counting
        subdomain_candidates = self._merge_candidates(
            all_subdomains,
            'subdomain',
            self.config.max_subdomains
        )
        
        endpoint_candidates = self._merge_candidates(
            all_endpoints,
            'endpoint',
            self.config.max_endpoints
        )
        
        # Filter to scope
        subdomain_candidates = self._filter_subdomain_candidates(subdomain_candidates)
        endpoint_candidates = self._filter_endpoint_candidates(endpoint_candidates)
        
        console.log(f"[green]Final: {len(subdomain_candidates)} subdomain candidates, {len(endpoint_candidates)} endpoint candidates")
        
        result = {
            'subdomains': subdomain_candidates,
            'endpoints': endpoint_candidates
        }
        
        # Save candidates
        self._save_candidates(result)
        
        return result
    
    def _generate_single_pass(
        self,
        summary: ReconSummary,
        temperature: float
    ):
        """Generate candidates in a single pass"""
        # Build prompt
        prompt = build_generation_prompt(
            domain=self.config.domain,
            summary=summary.model_dump(),
            max_subdomains=self.config.max_subdomains,
            max_endpoints=self.config.max_endpoints,
            schema=LLM_OUTPUT_SCHEMA
        )
        
        # Generate
        raw_output = self.client.generate(
            prompt=prompt,
            temperature=temperature,
            max_tokens=800,
            system=SYSTEM_PROMPT
        )
        
        # Parse response
        response = self.validator.parse_response(raw_output)
        
        # If failed, try one fix attempt
        if not response:
            console.log("[yellow]Attempting to fix invalid JSON...")
            fix_prompt = build_fix_json_prompt(raw_output, LLM_OUTPUT_SCHEMA)
            
            fixed_output = self.client.generate(
                prompt=fix_prompt,
                temperature=0.1,  # Lower temp for fixing
                max_tokens=800,
                system=SYSTEM_PROMPT
            )
            
            response = self.validator.parse_response(fixed_output)
        
        return response
    
    def _merge_candidates(
        self,
        items: List[str],
        item_type: str,
        max_count: int
    ) -> List[LLMCandidate]:
        """
        Merge candidates across passes, counting frequency
        
        Args:
            items: List of candidate strings
            item_type: 'subdomain' or 'endpoint'
            max_count: Maximum candidates to return
            
        Returns:
            List of LLMCandidate objects
        """
        # Count frequencies
        counter = Counter(items)
        
        # Sort by frequency (descending), then alphabetically
        sorted_items = sorted(
            counter.items(),
            key=lambda x: (-x[1], x[0])
        )
        
        # Take top N
        top_items = sorted_items[:max_count]
        
        # Convert to LLMCandidate objects
        candidates = [
            LLMCandidate(
                item=item,
                type=item_type,
                frequency=freq
            )
            for item, freq in top_items
        ]
        
        return candidates
    
    def _filter_subdomain_candidates(
        self,
        candidates: List[LLMCandidate]
    ) -> List[LLMCandidate]:
        """Filter subdomain candidates to scope"""
        filtered = []
        
        for candidate in candidates:
            if self.scope.is_subdomain_in_scope(candidate.item):
                filtered.append(candidate)
            else:
                console.log(f"[yellow]Filtering out-of-scope subdomain: {candidate.item}")
        
        return filtered
    
    def _filter_endpoint_candidates(
        self,
        candidates: List[LLMCandidate]
    ) -> List[LLMCandidate]:
        """Filter endpoint candidates to scope"""
        filtered = []
        
        for candidate in candidates:
            # If it's a full URL, check scope
            if candidate.item.startswith('http://') or candidate.item.startswith('https://'):
                if self.scope.is_url_in_scope(candidate.item):
                    filtered.append(candidate)
                else:
                    console.log(f"[yellow]Filtering out-of-scope endpoint: {candidate.item}")
            # If it's just a path, accept it (will be combined with in-scope base URLs during validation)
            elif candidate.item.startswith('/'):
                filtered.append(candidate)
            else:
                console.log(f"[yellow]Filtering invalid endpoint format: {candidate.item}")
        
        return filtered
    
    def _save_candidates(self, candidates: Dict[str, List[LLMCandidate]]):
        """Save candidates to storage"""
        data = {
            'subdomains': [c.model_dump() for c in candidates['subdomains']],
            'endpoints': [c.model_dump() for c in candidates['endpoints']]
        }
        
        self.storage.write_json("llm/candidates.json", data)
