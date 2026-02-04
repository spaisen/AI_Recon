"""
Main pipeline orchestrator for AI_Recon
"""

from datetime import datetime
from typing import Optional
from pathlib import Path
from rich.console import Console

from .config import ReconConfig
from .scope import ScopeValidator
from .storage import Storage
from .models import RunMetrics
from .recon.subdomains import SubdomainEnumerator
from .recon.probe import HostProber
from .recon.endpoints import EndpointEnumerator
from .recon.fingerprint import FingerprintAnalyzer
from .llm.generator import CandidateGenerator
from .validate.validate_hosts import HostValidator
from .validate.validate_endpoints import EndpointValidator
from .reporting import ReportGenerator

console = Console()


class Pipeline:
    """Main reconnaissance pipeline"""
    
    def __init__(self, config: ReconConfig):
        """
        Initialize pipeline
        
        Args:
            config: Recon configuration
        """
        self.config = config
        self.scope = ScopeValidator([config.domain])
        self.storage = Storage(config.run_dir)
        
        # Save config
        config.save(self.storage.get_path("config.json"))
    
    def run(self) -> RunMetrics:
        """
        Run the complete reconnaissance pipeline
        
        Returns:
            RunMetrics with results
        """
        start_time = datetime.now()
        
        console.log(f"[bold green]Starting AI_Recon pipeline for {self.config.domain}")
        console.log(f"[cyan]Run directory: {self.config.run_dir}")
        
        try:
            # Phase 1: Baseline reconnaissance
            console.log("\n[bold yellow]=== Phase 1: Baseline Reconnaissance ===")
            baseline_subdomains, baseline_hosts, baseline_endpoints = self._run_baseline()
            
            if self.config.baseline_only:
                console.log("[yellow]Baseline-only mode: skipping LLM and validation phases")
                return self._generate_baseline_metrics(start_time, baseline_subdomains, baseline_hosts, baseline_endpoints)
            
            # Phase 2: LLM analysis and generation
            if not self.config.llm_disable:
                console.log("\n[bold yellow]=== Phase 2: LLM Analysis ===")
                summary, llm_candidates = self._run_llm_analysis(
                    baseline_subdomains,
                    baseline_hosts,
                    baseline_endpoints
                )
                
                # Phase 3: Validation
                console.log("\n[bold yellow]=== Phase 3: Validation ===")
                validated_hosts, validated_endpoints = self._run_validation(
                    llm_candidates,
                    baseline_hosts
                )
            else:
                console.log("[yellow]LLM disabled: skipping LLM and validation phases")
                llm_candidates = {'subdomains': [], 'endpoints': []}
                validated_hosts = []
                validated_endpoints = []
            
            # Phase 4: Reporting
            console.log("\n[bold yellow]=== Phase 4: Report Generation ===")
            metrics = self._generate_report(
                start_time,
                baseline_subdomains,
                baseline_hosts,
                baseline_endpoints,
                llm_candidates,
                validated_hosts,
                validated_endpoints
            )
            
            console.log("\n[bold green]Pipeline completed successfully!")
            console.log(f"[cyan]Results saved to: {self.config.run_dir}")
            
            return metrics
        
        except Exception as e:
            console.log(f"\n[bold red]Pipeline failed: {e}")
            raise
    
    def _run_baseline(self):
        """Run baseline reconnaissance phase"""
        
        # Subdomain enumeration
        enumerator = SubdomainEnumerator(self.config, self.scope, self.storage)
        subdomains = enumerator.enumerate()
        
        if not subdomains:
            console.log("[red]No subdomains discovered! Check your tools and domain.")
            return [], [], []
        
        # Host probing
        prober = HostProber(self.config, self.storage)
        hosts = prober.probe(subdomains)
        
        if not hosts:
            console.log("[yellow]No active hosts found!")
            return subdomains, [], []
        
        # Endpoint enumeration
        base_urls = prober.get_base_urls(hosts)
        endpoint_enum = EndpointEnumerator(self.config, self.scope, self.storage)
        endpoints = endpoint_enum.enumerate(base_urls)
        
        return subdomains, hosts, endpoints
    
    def _run_llm_analysis(self, subdomains, hosts, endpoints):
        """Run LLM analysis and generation phase"""
        
        # Build summary
        analyzer = FingerprintAnalyzer(self.scope)
        summary = analyzer.build_summary(
            self.config.domain,
            subdomains,
            hosts,
            endpoints
        )
        
        # Save summary
        self.storage.write_json("llm/summary.json", summary)
        
        # Generate candidates
        generator = CandidateGenerator(self.config, self.scope, self.storage)
        candidates = generator.generate(summary)
        
        return summary, candidates
    
    def _run_validation(self, candidates, baseline_hosts):
        """Run validation phase"""
        
        # Validate subdomains
        host_validator = HostValidator(self.config, self.storage)
        validated_hosts = host_validator.validate(
            candidates.get('subdomains', [])
        )
        
        # Validate endpoints
        endpoint_validator = EndpointValidator(self.config, self.storage)
        validated_endpoints = endpoint_validator.validate(
            candidates.get('endpoints', []),
            baseline_hosts
        )
        
        return validated_hosts, validated_endpoints
    
    def _generate_report(
        self,
        start_time,
        baseline_subdomains,
        baseline_hosts,
        baseline_endpoints,
        llm_candidates,
        validated_hosts,
        validated_endpoints
    ):
        """Generate final report"""
        
        reporter = ReportGenerator(self.config, self.storage)
        metrics = reporter.generate(
            start_time,
            baseline_subdomains,
            baseline_hosts,
            baseline_endpoints,
            llm_candidates,
            validated_hosts,
            validated_endpoints
        )
        
        return metrics
    
    def _generate_baseline_metrics(self, start_time, subdomains, hosts, endpoints):
        """Generate metrics for baseline-only mode"""
        
        metrics = RunMetrics(
            domain=self.config.domain,
            start_time=start_time,
            end_time=datetime.now(),
            baseline_subdomains=len(subdomains),
            baseline_active_hosts=len(hosts),
            baseline_endpoints=len(endpoints),
            tools_used=self.config.tools,
            ollama_model=self.config.ollama_model
        )
        
        # Save minimal report
        self.storage.write_json("report/metrics.json", metrics)
        
        return metrics
