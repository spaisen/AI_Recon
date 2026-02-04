"""
Command-line interface for AI_Recon
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, List
import typer
from rich.console import Console
from rich.table import Table

from .config import ReconConfig, detect_ollama_url, auto_detect_tools
from .pipeline import Pipeline
from .storage import Storage
from .utils import create_timestamp
from .tooling import check_tool_availability

app = typer.Typer(
    help="AI_Recon: LLM-assisted reconnaissance pipeline",
    add_completion=False
)
console = Console()


@app.command()
def run(
    domain: str = typer.Argument(..., help="Target domain to scan"),
    run_dir: Optional[Path] = typer.Option(
        None,
        help="Run directory (default: runs/<domain>/<timestamp>)"
    ),
    tools: Optional[str] = typer.Option(
        None,
        help="Comma-separated list of tools to use (default: auto-detect)"
    ),
    ollama_url: Optional[str] = typer.Option(
        None,
        help="Ollama API URL (default: auto-detect)"
    ),
    model: str = typer.Option(
        "llama3.2:3b",
        "--model", "-m",
        help="Ollama model to use"
    ),
    multi_pass: int = typer.Option(
        3,
        help="Number of LLM generation passes"
    ),
    temperature: float = typer.Option(
        0.3,
        help="LLM temperature"
    ),
    max_subdomains: int = typer.Option(
        250,
        help="Maximum subdomain candidates from LLM"
    ),
    max_endpoints: int = typer.Option(
        250,
        help="Maximum endpoint candidates from LLM"
    ),
    concurrency: int = typer.Option(
        60,
        help="Concurrent HTTP requests"
    ),
    rps: int = typer.Option(
        10,
        help="Requests per second limit"
    ),
    http_timeout: int = typer.Option(
        10,
        help="HTTP timeout in seconds"
    ),
    dns_timeout: int = typer.Option(
        5,
        help="DNS timeout in seconds"
    ),
    baseline_only: bool = typer.Option(
        False,
        "--baseline-only",
        help="Run only baseline recon (skip LLM)"
    ),
    llm_disable: bool = typer.Option(
        False,
        "--no-llm",
        help="Disable LLM generation"
    ),
):
    """
    Run the complete AI_Recon pipeline
    
    This performs:
    1. Baseline reconnaissance (subdomains, hosts, endpoints)
    2. LLM-based candidate generation
    3. Validation of LLM candidates
    4. Report generation
    """
    
    console.print("[bold cyan]AI_Recon[/bold cyan] - LLM-Assisted Reconnaissance\n")
    
    # Determine run directory
    if not run_dir:
        timestamp = create_timestamp()
        run_dir = Path("runs") / domain / timestamp
    
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    
    # Auto-detect tools if not specified
    if tools:
        tool_list = [t.strip() for t in tools.split(',')]
    else:
        console.log("[cyan]Auto-detecting installed tools...")
        tool_list = auto_detect_tools()
        
        if not tool_list:
            console.print("[red]Error: No reconnaissance tools found!")
            console.print("[yellow]Please install tools using pdtm or manually")
            sys.exit(3)
    
    # Check tool availability
    availability = check_tool_availability(tool_list)
    missing = [tool for tool, avail in availability.items() if not avail]
    
    if missing:
        console.print(f"[red]Error: Missing required tools: {', '.join(missing)}")
        sys.exit(3)
    
    console.log(f"[green]Using tools: {', '.join(tool_list)}")
    
    # Auto-detect Ollama URL if not specified
    if not ollama_url:
        ollama_url = detect_ollama_url()
    
    console.log(f"[cyan]Ollama URL: {ollama_url}")
    console.log(f"[cyan]Model: {model}\n")
    
    # Create config
    try:
        config = ReconConfig(
            domain=domain,
            run_dir=run_dir,
            tools=tool_list,
            ollama_url=ollama_url,
            ollama_model=model,
            multi_pass=multi_pass,
            temperature=temperature,
            max_subdomains=max_subdomains,
            max_endpoints=max_endpoints,
            concurrency=concurrency,
            rps=rps,
            http_timeout=http_timeout,
            dns_timeout=dns_timeout,
            baseline_only=baseline_only,
            llm_disable=llm_disable
        )
    except Exception as e:
        console.print(f"[red]Error: Invalid configuration: {e}")
        sys.exit(2)
    
    # Run pipeline
    try:
        pipeline = Pipeline(config)
        metrics = pipeline.run()
        
        # Display summary
        _display_summary(metrics)
        
        sys.exit(0)
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(5)


@app.command()
def baseline(
    domain: str = typer.Argument(..., help="Target domain"),
    run_dir: Optional[Path] = typer.Option(None, help="Run directory")
):
    """
    Run only baseline reconnaissance (no LLM)
    """
    # Call main run with baseline_only flag
    run(
        domain=domain,
        run_dir=run_dir,
        baseline_only=True
    )


@app.command()
def version():
    """
    Show version information
    """
    from . import __version__
    console.print(f"AI_Recon version {__version__}")


@app.command()
def check():
    """
    Check tool availability and configuration
    """
    console.print("[bold cyan]AI_Recon Configuration Check\n")
    
    # Check tools
    console.print("[bold]Checking reconnaissance tools...")
    tools_to_check = [
        "subfinder", "amass", "httpx", "katana",
        "gau", "waybackurls", "dnsx", "naabu"
    ]
    
    availability = check_tool_availability(tools_to_check)
    
    table = Table(title="Tool Availability")
    table.add_column("Tool", style="cyan")
    table.add_column("Status", style="green")
    
    for tool, available in availability.items():
        status = "✓ Installed" if available else "✗ Missing"
        style = "green" if available else "red"
        table.add_row(tool, f"[{style}]{status}[/{style}]")
    
    console.print(table)
    
    # Check Ollama
    console.print("\n[bold]Checking Ollama connection...")
    ollama_url = detect_ollama_url()
    console.print(f"Detected URL: {ollama_url}")
    
    try:
        from .llm.ollama_client import OllamaClient
        client = OllamaClient(base_url=ollama_url)
        models = client.list_models()
        
        if models:
            console.print(f"[green]✓ Connected! Available models: {', '.join(models[:5])}")
        else:
            console.print("[yellow]⚠ Connected but no models found")
    except Exception as e:
        console.print(f"[red]✗ Failed to connect: {e}")


def _display_summary(metrics):
    """Display summary table of results"""
    
    console.print("\n[bold green]Run Summary\n")
    
    table = Table(title=f"Results for {metrics.domain}")
    table.add_column("Phase", style="cyan")
    table.add_column("Metric", style="white")
    table.add_column("Count", style="yellow", justify="right")
    
    table.add_row("Baseline", "Subdomains", str(metrics.baseline_subdomains))
    table.add_row("", "Active Hosts", str(metrics.baseline_active_hosts))
    table.add_row("", "Endpoints", str(metrics.baseline_endpoints))
    
    if metrics.llm_suggested_subdomains > 0 or metrics.llm_suggested_endpoints > 0:
        table.add_row("LLM", "Suggested Subdomains", str(metrics.llm_suggested_subdomains))
        table.add_row("", "Suggested Endpoints", str(metrics.llm_suggested_endpoints))
        table.add_row("", "Validated Subdomains", str(metrics.validated_subdomains))
        table.add_row("", "Validated Endpoints", str(metrics.validated_endpoints))
        
        table.add_row(
            "New Findings",
            "New Subdomains",
            f"[bold green]{metrics.new_valid_subdomains}[/bold green]"
        )
        table.add_row(
            "",
            "New Endpoints",
            f"[bold green]{metrics.new_valid_endpoints}[/bold green]"
        )
        
        table.add_row(
            "Efficiency",
            "Precision",
            f"{metrics.precision:.1%}"
        )
        table.add_row(
            "",
            "Probes/Valid",
            f"{metrics.probes_per_valid:.2f}"
        )
    
    console.print(table)


def main():
    """Main entry point"""
    app()


if __name__ == "__main__":
    main()
