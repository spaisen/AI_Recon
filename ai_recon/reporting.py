"""
Report generation from reconnaissance results
"""

from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path
from rich.console import Console

from .config import ReconConfig
from .models import (
    RunMetrics,
    ValidationResult,
    LLMCandidate,
    ActiveHost,
    Endpoint
)
from .storage import Storage

console = Console()


class ReportGenerator:
    """Generates reports from reconnaissance run"""
    
    def __init__(
        self,
        config: ReconConfig,
        storage: Storage
    ):
        """
        Initialize report generator
        
        Args:
            config: Recon configuration
            storage: Storage handler
        """
        self.config = config
        self.storage = storage
    
    def generate(
        self,
        start_time: datetime,
        baseline_subdomains: List[str],
        baseline_hosts: List[ActiveHost],
        baseline_endpoints: List[Endpoint],
        llm_candidates: Dict[str, List[LLMCandidate]],
        validated_hosts: List[ValidationResult],
        validated_endpoints: List[ValidationResult]
    ):
        """
        Generate comprehensive report
        
        Args:
            start_time: Run start time
            baseline_subdomains: Baseline discovered subdomains
            baseline_hosts: Baseline active hosts
            baseline_endpoints: Baseline endpoints
            llm_candidates: LLM-generated candidates
            validated_hosts: Validated subdomain results
            validated_endpoints: Validated endpoint results
        """
        console.log("[bold cyan]Generating report...")
        
        end_time = datetime.now()
        
        # Calculate metrics
        metrics = self._calculate_metrics(
            start_time,
            end_time,
            baseline_subdomains,
            baseline_hosts,
            baseline_endpoints,
            llm_candidates,
            validated_hosts,
            validated_endpoints
        )
        
        # Identify new findings
        new_findings = self._identify_new_findings(
            baseline_subdomains,
            baseline_endpoints,
            validated_hosts,
            validated_endpoints
        )
        
        # Generate JSON report
        json_report = self._build_json_report(metrics, new_findings)
        self.storage.write_json("report/report.json", json_report)
        
        # Generate Markdown report
        md_report = self._build_markdown_report(metrics, new_findings)
        self.storage.write_text("report/report.md", md_report)
        
        console.log("[green]Report generated successfully")
        
        return metrics
    
    def _calculate_metrics(
        self,
        start_time: datetime,
        end_time: datetime,
        baseline_subdomains: List[str],
        baseline_hosts: List[ActiveHost],
        baseline_endpoints: List[Endpoint],
        llm_candidates: Dict[str, List[LLMCandidate]],
        validated_hosts: List[ValidationResult],
        validated_endpoints: List[ValidationResult]
    ) -> RunMetrics:
        """Calculate run metrics"""
        
        # Count validated items
        valid_hosts = [v for v in validated_hosts if v.is_valid]
        valid_endpoints = [v for v in validated_endpoints if v.is_valid]
        
        # Count new discoveries
        baseline_subdomain_set = set(baseline_subdomains)
        new_subdomains = [
            v for v in valid_hosts 
            if v.candidate not in baseline_subdomain_set
        ]
        
        baseline_endpoint_set = set(e.url for e in baseline_endpoints)
        new_endpoints = [
            v for v in valid_endpoints
            if v.candidate not in baseline_endpoint_set
        ]
        
        # Calculate precision
        total_suggested = (
            len(llm_candidates.get('subdomains', [])) +
            len(llm_candidates.get('endpoints', []))
        )
        total_validated = len(valid_hosts) + len(valid_endpoints)
        
        precision = total_validated / total_suggested if total_suggested > 0 else 0.0
        
        # Calculate probes per valid
        total_probes = len(validated_hosts) + len(validated_endpoints)
        probes_per_valid = total_probes / total_validated if total_validated > 0 else 0.0
        
        metrics = RunMetrics(
            domain=self.config.domain,
            start_time=start_time,
            end_time=end_time,
            baseline_subdomains=len(baseline_subdomains),
            baseline_active_hosts=len(baseline_hosts),
            baseline_endpoints=len(baseline_endpoints),
            llm_suggested_subdomains=len(llm_candidates.get('subdomains', [])),
            llm_suggested_endpoints=len(llm_candidates.get('endpoints', [])),
            validated_subdomains=len(valid_hosts),
            validated_endpoints=len(valid_endpoints),
            new_valid_subdomains=len(new_subdomains),
            new_valid_endpoints=len(new_endpoints),
            precision=precision,
            probes_per_valid=probes_per_valid,
            tools_used=self.config.tools,
            ollama_model=self.config.ollama_model
        )
        
        return metrics
    
    def _identify_new_findings(
        self,
        baseline_subdomains: List[str],
        baseline_endpoints: List[Endpoint],
        validated_hosts: List[ValidationResult],
        validated_endpoints: List[ValidationResult]
    ) -> Dict[str, List[str]]:
        """Identify findings that are new (not in baseline)"""
        
        baseline_subdomain_set = set(baseline_subdomains)
        baseline_endpoint_set = set(e.url for e in baseline_endpoints)
        
        new_subdomains = [
            v.candidate for v in validated_hosts
            if v.is_valid and v.candidate not in baseline_subdomain_set
        ]
        
        new_endpoints = [
            v.candidate for v in validated_endpoints
            if v.is_valid and v.candidate not in baseline_endpoint_set
        ]
        
        return {
            'subdomains': new_subdomains,
            'endpoints': new_endpoints
        }
    
    def _build_json_report(
        self,
        metrics: RunMetrics,
        new_findings: Dict[str, List[str]]
    ) -> Dict[str, Any]:
        """Build JSON report"""
        
        return {
            'metadata': {
                'domain': metrics.domain,
                'start_time': metrics.start_time.isoformat(),
                'end_time': metrics.end_time.isoformat() if metrics.end_time else None,
                'duration_seconds': (
                    (metrics.end_time - metrics.start_time).total_seconds()
                    if metrics.end_time else None
                ),
                'tools_used': metrics.tools_used,
                'ollama_model': metrics.ollama_model
            },
            'baseline': {
                'subdomains': metrics.baseline_subdomains,
                'active_hosts': metrics.baseline_active_hosts,
                'endpoints': metrics.baseline_endpoints
            },
            'llm': {
                'suggested_subdomains': metrics.llm_suggested_subdomains,
                'suggested_endpoints': metrics.llm_suggested_endpoints,
                'validated_subdomains': metrics.validated_subdomains,
                'validated_endpoints': metrics.validated_endpoints
            },
            'new_findings': new_findings,
            'metrics': {
                'new_valid_subdomains': metrics.new_valid_subdomains,
                'new_valid_endpoints': metrics.new_valid_endpoints,
                'precision': round(metrics.precision, 3),
                'probes_per_valid': round(metrics.probes_per_valid, 2)
            }
        }
    
    def _build_markdown_report(
        self,
        metrics: RunMetrics,
        new_findings: Dict[str, List[str]]
    ) -> str:
        """Build Markdown report"""
        
        duration = (
            (metrics.end_time - metrics.start_time).total_seconds()
            if metrics.end_time else 0
        )
        
        report = f"""# AI_Recon Report

## Run Summary

- **Domain:** {metrics.domain}
- **Start Time:** {metrics.start_time.strftime('%Y-%m-%d %H:%M:%S')}
- **End Time:** {metrics.end_time.strftime('%Y-%m-%d %H:%M:%S') if metrics.end_time else 'N/A'}
- **Duration:** {duration:.1f} seconds
- **Tools Used:** {', '.join(metrics.tools_used)}
- **LLM Model:** {metrics.ollama_model}

## Baseline Results

| Metric | Count |
|--------|-------|
| Subdomains Discovered | {metrics.baseline_subdomains} |
| Active Hosts | {metrics.baseline_active_hosts} |
| Endpoints Found | {metrics.baseline_endpoints} |

## LLM Analysis

| Metric | Count |
|--------|-------|
| Subdomains Suggested | {metrics.llm_suggested_subdomains} |
| Endpoints Suggested | {metrics.llm_suggested_endpoints} |
| Subdomains Validated | {metrics.validated_subdomains} |
| Endpoints Validated | {metrics.validated_endpoints} |

## New Findings (LLM-Discovered)

### New Subdomains ({metrics.new_valid_subdomains})

"""
        
        if new_findings['subdomains']:
            for subdomain in new_findings['subdomains']:
                report += f"- `{subdomain}`\n"
        else:
            report += "*None*\n"
        
        report += f"""
### New Endpoints ({metrics.new_valid_endpoints})

"""
        
        if new_findings['endpoints']:
            for endpoint in new_findings['endpoints'][:50]:  # Limit to 50 for readability
                report += f"- `{endpoint}`\n"
            if len(new_findings['endpoints']) > 50:
                report += f"\n*... and {len(new_findings['endpoints']) - 50} more*\n"
        else:
            report += "*None*\n"
        
        report += f"""
## Performance Metrics

- **Precision:** {metrics.precision:.1%} (validated / suggested)
- **Probes per Valid Finding:** {metrics.probes_per_valid:.2f}
- **Total New Assets Found:** {metrics.new_valid_subdomains + metrics.new_valid_endpoints}

## Notes

This report was generated by AI_Recon, an LLM-assisted reconnaissance pipeline.
The LLM layer analyzed baseline reconnaissance data and suggested additional assets
based on observed naming patterns and technology fingerprints. All suggestions were
then safely validated through DNS resolution and HTTP probing.

"""
        
        return report
