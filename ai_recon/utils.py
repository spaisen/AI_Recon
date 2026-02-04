"""
Utility functions for AI_Recon
"""

import asyncio
import hashlib
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse, urljoin
from pathlib import Path
from datetime import datetime
import re


def normalize_url(url: str) -> str:
    """
    Normalize a URL for deduplication
    
    Args:
        url: URL to normalize
        
    Returns:
        Normalized URL (lowercase, no fragment, sorted params)
    """
    try:
        parsed = urlparse(url.lower().strip())
        
        # Remove fragment
        normalized = parsed._replace(fragment='')
        
        # Reconstruct
        result = normalized.geturl()
        
        return result
    except Exception:
        return url.lower().strip()


def extract_path_prefix(url: str, max_depth: int = 2) -> Optional[str]:
    """
    Extract path prefix from URL for pattern analysis
    
    Args:
        url: URL to extract from
        max_depth: Maximum path depth to include
        
    Returns:
        Path prefix (e.g., '/api/v1')
    """
    try:
        parsed = urlparse(url)
        path = parsed.path.rstrip('/')
        
        if not path or path == '/':
            return '/'
        
        parts = [p for p in path.split('/') if p][:max_depth]
        return '/' + '/'.join(parts)
    except Exception:
        return None


def extract_api_version(url: str) -> Optional[str]:
    """
    Extract API version from URL if present
    
    Args:
        url: URL to check
        
    Returns:
        Version string (e.g., 'v1', 'v2.0') or None
    """
    patterns = [
        r'/v(\d+(?:\.\d+)?)',
        r'/api/v(\d+(?:\.\d+)?)',
        r'api-v(\d+)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url.lower())
        if match:
            return f"v{match.group(1)}"
    
    return None


def extract_file_extension(url: str) -> Optional[str]:
    """
    Extract file extension from URL
    
    Args:
        url: URL to check
        
    Returns:
        Extension (e.g., 'json', 'xml') or None
    """
    try:
        parsed = urlparse(url)
        path = parsed.path
        
        if '.' in path:
            ext = path.rsplit('.', 1)[-1].lower()
            # Ignore query params that might look like extensions
            if len(ext) <= 5 and ext.isalnum():
                return ext
    except Exception:
        pass
    
    return None


def get_base_url(url: str) -> str:
    """
    Get base URL (scheme + netloc + port)
    
    Args:
        url: Full URL
        
    Returns:
        Base URL (e.g., 'https://api.example.com:8443')
    """
    try:
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"
    except Exception:
        return url


def compute_hash(text: str, length: int = 8) -> str:
    """
    Compute a short hash of text
    
    Args:
        text: Text to hash
        length: Length of hash to return
        
    Returns:
        Hex hash string
    """
    return hashlib.sha256(text.encode()).hexdigest()[:length]


def create_timestamp() -> str:
    """
    Create a timestamp string for run directories
    
    Returns:
        Timestamp in format YYYYMMDD_HHMMSS
    """
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def parse_httpx_json(line: str) -> Optional[Dict[str, Any]]:
    """
    Parse a line of httpx JSON output
    
    Args:
        line: JSON line from httpx
        
    Returns:
        Parsed dict or None if invalid
    """
    import orjson
    
    try:
        return orjson.loads(line)
    except Exception:
        return None


def parse_katana_json(line: str) -> Optional[str]:
    """
    Parse a line of katana JSON output and extract URL
    
    Args:
        line: JSON line from katana
        
    Returns:
        URL string or None
    """
    import orjson
    
    try:
        data = orjson.loads(line)
        return data.get('request', {}).get('endpoint') or data.get('url')
    except Exception:
        return None


async def run_with_semaphore(
    coroutines: List,
    max_concurrent: int = 10
) -> List[Any]:
    """
    Run coroutines with concurrency limit
    
    Args:
        coroutines: List of coroutines to run
        max_concurrent: Maximum concurrent tasks
        
    Returns:
        List of results
    """
    semaphore = asyncio.Semaphore(max_concurrent)
    
    async def bounded_coro(coro):
        async with semaphore:
            return await coro
    
    return await asyncio.gather(
        *[bounded_coro(coro) for coro in coroutines],
        return_exceptions=True
    )


def count_frequency(items: List[str]) -> Dict[str, int]:
    """
    Count frequency of items
    
    Args:
        items: List of items
        
    Returns:
        Dict mapping item to count
    """
    freq: Dict[str, int] = {}
    for item in items:
        freq[item] = freq.get(item, 0) + 1
    return freq


def get_top_items(freq_dict: Dict[str, int], top_n: int = 10) -> Dict[str, int]:
    """
    Get top N items from frequency dict
    
    Args:
        freq_dict: Frequency dictionary
        top_n: Number of top items to return
        
    Returns:
        Dict with top N items
    """
    sorted_items = sorted(freq_dict.items(), key=lambda x: x[1], reverse=True)
    return dict(sorted_items[:top_n])
