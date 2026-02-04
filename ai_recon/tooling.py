"""
Wrappers for external reconnaissance tools
"""

import subprocess
import tempfile
from typing import List, Optional, Dict, Any
from pathlib import Path
from rich.console import Console

from .models import ActiveHost, Endpoint
from .utils import parse_httpx_json, parse_katana_json

console = Console()


class ToolRunner:
    """Wrapper for running external recon tools"""
    
    def __init__(self, timeout: int = 300):
        """
        Initialize tool runner
        
        Args:
            timeout: Default timeout for tool execution in seconds
        """
        self.timeout = timeout
    
    def _run_command(
        self,
        cmd: List[str],
        input_data: Optional[str] = None,
        timeout: Optional[int] = None
    ) -> subprocess.CompletedProcess:
        """
        Run a shell command
        
        Args:
            cmd: Command and arguments
            input_data: Optional stdin input
            timeout: Command timeout
            
        Returns:
            CompletedProcess result
        """
        timeout = timeout or self.timeout
        
        try:
            result = subprocess.run(
                cmd,
                input=input_data.encode() if input_data else None,
                capture_output=True,
                timeout=timeout,
                check=False
            )
            return result
        except subprocess.TimeoutExpired:
            console.log(f"[yellow]Command timed out after {timeout}s: {' '.join(cmd)}")
            raise
        except Exception as e:
            console.log(f"[red]Command failed: {' '.join(cmd)}: {e}")
            raise
    
    def run_subfinder(self, domain: str) -> List[str]:
        """
        Run subfinder for subdomain enumeration
        
        Args:
            domain: Target domain
            
        Returns:
            List of discovered subdomains
        """
        console.log(f"[cyan]Running subfinder on {domain}...")
        
        cmd = ["subfinder", "-d", domain, "-silent", "-all"]
        result = self._run_command(cmd)
        
        if result.returncode != 0:
            console.log(f"[yellow]subfinder returned non-zero: {result.returncode}")
        
        subdomains = [
            line.strip() 
            for line in result.stdout.decode('utf-8', errors='ignore').split('\n')
            if line.strip()
        ]
        
        console.log(f"[green]subfinder found {len(subdomains)} subdomains")
        return subdomains
    
    def run_amass(self, domain: str) -> List[str]:
        """
        Run amass for subdomain enumeration
        
        Args:
            domain: Target domain
            
        Returns:
            List of discovered subdomains
        """
        console.log(f"[cyan]Running amass on {domain}...")
        
        cmd = ["amass", "enum", "-passive", "-d", domain]
        result = self._run_command(cmd, timeout=600)  # amass can be slow
        
        if result.returncode != 0:
            console.log(f"[yellow]amass returned non-zero: {result.returncode}")
        
        subdomains = [
            line.strip()
            for line in result.stdout.decode('utf-8', errors='ignore').split('\n')
            if line.strip()
        ]
        
        console.log(f"[green]amass found {len(subdomains)} subdomains")
        return subdomains
    
    def run_httpx(
        self,
        targets: List[str],
        threads: int = 50,
        timeout: int = 10
    ) -> List[ActiveHost]:
        """
        Run httpx to probe live hosts
        
        Args:
            targets: List of hosts/URLs to probe
            threads: Number of threads
            timeout: HTTP timeout in seconds
            
        Returns:
            List of ActiveHost objects
        """
        console.log(f"[cyan]Running httpx on {len(targets)} targets...")
        
        if not targets:
            return []
        
        # Write targets to temp file
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write('\n'.join(targets))
            temp_file = f.name
        
        try:
            cmd = [
                "httpx",
                "-silent",
                "-json",
                "-title",
                "-tech-detect",
                "-status-code",
                "-web-server",
                "-content-type",
                "-content-length",
                "-follow-redirects",
                "-timeout", str(timeout),
                "-threads", str(threads),
                "-l", temp_file
            ]
            
            result = self._run_command(cmd, timeout=len(targets) * 2 + 60)
            
            hosts = []
            for line in result.stdout.decode('utf-8', errors='ignore').split('\n'):
                if not line.strip():
                    continue
                
                data = parse_httpx_json(line)
                if not data:
                    continue
                
                try:
                    from urllib.parse import urlparse
                    parsed = urlparse(data.get('url', ''))
                    
                    host = ActiveHost(
                        url=data.get('url', ''),
                        status_code=data.get('status_code'),
                        title=data.get('title'),
                        webserver=data.get('webserver'),
                        tech=data.get('tech', []),
                        content_type=data.get('content_type'),
                        content_length=data.get('content_length'),
                        scheme=parsed.scheme or 'https',
                        host=parsed.netloc or '',
                        port=parsed.port or (443 if parsed.scheme == 'https' else 80)
                    )
                    hosts.append(host)
                except Exception as e:
                    console.log(f"[yellow]Failed to parse httpx output: {e}")
                    continue
            
            console.log(f"[green]httpx found {len(hosts)} active hosts")
            return hosts
        
        finally:
            # Cleanup temp file
            Path(temp_file).unlink(missing_ok=True)
    
    def run_katana(
        self,
        base_urls: List[str],
        depth: int = 2
    ) -> List[str]:
        """
        Run katana for endpoint discovery
        
        Args:
            base_urls: List of base URLs to crawl
            depth: Crawl depth
            
        Returns:
            List of discovered URLs
        """
        console.log(f"[cyan]Running katana on {len(base_urls)} base URLs...")
        
        if not base_urls:
            return []
        
        # Write base URLs to temp file
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write('\n'.join(base_urls))
            temp_file = f.name
        
        try:
            cmd = [
                "katana",
                "-silent",
                "-json",
                "-list", temp_file,
                "-depth", str(depth),
                "-js-crawl",
                "-known-files", "all",
                "-ef", "woff,woff2,ttf,png,jpg,jpeg,gif,svg,css,ico"
            ]
            
            result = self._run_command(cmd, timeout=len(base_urls) * 30 + 120)
            
            urls = []
            for line in result.stdout.decode('utf-8', errors='ignore').split('\n'):
                if not line.strip():
                    continue
                
                url = parse_katana_json(line)
                if url:
                    urls.append(url)
            
            console.log(f"[green]katana found {len(urls)} endpoints")
            return urls
        
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    def run_gau(self, domain: str) -> List[str]:
        """
        Run gau (getallurls) for historical URLs
        
        Args:
            domain: Target domain
            
        Returns:
            List of URLs
        """
        console.log(f"[cyan]Running gau on {domain}...")
        
        cmd = ["gau", "--subs", domain]
        result = self._run_command(cmd, timeout=180)
        
        urls = [
            line.strip()
            for line in result.stdout.decode('utf-8', errors='ignore').split('\n')
            if line.strip()
        ]
        
        console.log(f"[green]gau found {len(urls)} URLs")
        return urls
    
    def run_waybackurls(self, domain: str) -> List[str]:
        """
        Run waybackurls for historical URLs from Wayback Machine
        
        Args:
            domain: Target domain
            
        Returns:
            List of URLs
        """
        console.log(f"[cyan]Running waybackurls on {domain}...")
        
        cmd = ["waybackurls", domain]
        result = self._run_command(cmd, timeout=180)
        
        urls = [
            line.strip()
            for line in result.stdout.decode('utf-8', errors='ignore').split('\n')
            if line.strip()
        ]
        
        console.log(f"[green]waybackurls found {len(urls)} URLs")
        return urls


def check_tool_availability(tools: List[str]) -> Dict[str, bool]:
    """
    Check which tools are available on the system
    
    Args:
        tools: List of tool names to check
        
    Returns:
        Dict mapping tool name to availability
    """
    availability = {}
    
    for tool in tools:
        result = subprocess.run(
            ["which", tool],
            capture_output=True,
            check=False
        )
        availability[tool] = result.returncode == 0
    
    return availability
