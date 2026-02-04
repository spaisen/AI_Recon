"""
Storage and persistence for AI_Recon artifacts
"""

import orjson
import aiofiles
from pathlib import Path
from typing import List, Dict, Any, TypeVar, Generic
from pydantic import BaseModel


T = TypeVar('T', bound=BaseModel)


class Storage:
    """Handles reading/writing of recon artifacts"""
    
    def __init__(self, run_dir: Path):
        """
        Initialize storage for a run
        
        Args:
            run_dir: Root directory for this run
        """
        self.run_dir = Path(run_dir)
        self._ensure_structure()
    
    def _ensure_structure(self):
        """Create directory structure for the run"""
        dirs = [
            self.run_dir,
            self.run_dir / "baseline",
            self.run_dir / "llm",
            self.run_dir / "validated",
            self.run_dir / "report",
        ]
        
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)
    
    def write_text(self, subpath: str, content: str):
        """Write text content to file"""
        path = self.run_dir / subpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
    
    def read_text(self, subpath: str) -> str:
        """Read text content from file"""
        path = self.run_dir / subpath
        return path.read_text(encoding='utf-8')
    
    def write_json(self, subpath: str, data: Any):
        """Write JSON data to file"""
        path = self.run_dir / subpath
        path.parent.mkdir(parents=True, exist_ok=True)
        
        if isinstance(data, BaseModel):
            content = data.model_dump(mode='json')
        else:
            content = data
        
        with open(path, 'wb') as f:
            f.write(orjson.dumps(content, option=orjson.OPT_INDENT_2))
    
    def read_json(self, subpath: str) -> Dict[str, Any]:
        """Read JSON data from file"""
        path = self.run_dir / subpath
        with open(path, 'rb') as f:
            return orjson.loads(f.read())
    
    def write_jsonl(self, subpath: str, items: List[Any]):
        """Write items as JSON lines"""
        path = self.run_dir / subpath
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'wb') as f:
            for item in items:
                if isinstance(item, BaseModel):
                    data = item.model_dump(mode='json')
                else:
                    data = item
                f.write(orjson.dumps(data) + b'\n')
    
    def read_jsonl(self, subpath: str) -> List[Dict[str, Any]]:
        """Read JSON lines from file"""
        path = self.run_dir / subpath
        
        if not path.exists():
            return []
        
        items = []
        with open(path, 'rb') as f:
            for line in f:
                line = line.strip()
                if line:
                    items.append(orjson.loads(line))
        
        return items
    
    def append_jsonl(self, subpath: str, item: Any):
        """Append a single item to JSON lines file"""
        path = self.run_dir / subpath
        path.parent.mkdir(parents=True, exist_ok=True)
        
        if isinstance(item, BaseModel):
            data = item.model_dump(mode='json')
        else:
            data = item
        
        with open(path, 'ab') as f:
            f.write(orjson.dumps(data) + b'\n')
    
    async def write_jsonl_async(self, subpath: str, items: List[Any]):
        """Write items as JSON lines asynchronously"""
        path = self.run_dir / subpath
        path.parent.mkdir(parents=True, exist_ok=True)
        
        async with aiofiles.open(path, 'wb') as f:
            for item in items:
                if isinstance(item, BaseModel):
                    data = item.model_dump(mode='json')
                else:
                    data = item
                await f.write(orjson.dumps(data) + b'\n')
    
    def write_lines(self, subpath: str, lines: List[str]):
        """Write lines to text file"""
        path = self.run_dir / subpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    
    def read_lines(self, subpath: str) -> List[str]:
        """Read lines from text file"""
        path = self.run_dir / subpath
        
        if not path.exists():
            return []
        
        content = path.read_text(encoding='utf-8')
        return [line.strip() for line in content.split('\n') if line.strip()]
    
    def exists(self, subpath: str) -> bool:
        """Check if file exists"""
        return (self.run_dir / subpath).exists()
    
    def get_path(self, subpath: str) -> Path:
        """Get full path for a subpath"""
        return self.run_dir / subpath
