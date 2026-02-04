"""
JSON schema validation for LLM responses
"""

import re
import orjson
from typing import Optional, Dict, Any
from rich.console import Console

from ..models import LLMResponse

console = Console()


class SchemaValidator:
    """Validates and parses LLM JSON responses"""
    
    @staticmethod
    def extract_json(text: str) -> Optional[str]:
        """
        Extract JSON from text that might contain markdown or other formatting
        
        Args:
            text: Raw text from LLM
            
        Returns:
            Extracted JSON string or None
        """
        # Remove markdown code blocks
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        
        # Try to find JSON object
        # Look for outermost braces
        start = text.find('{')
        if start == -1:
            return None
        
        # Find matching closing brace
        brace_count = 0
        end = start
        
        for i in range(start, len(text)):
            if text[i] == '{':
                brace_count += 1
            elif text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    end = i + 1
                    break
        
        if brace_count != 0:
            return None
        
        return text[start:end].strip()
    
    @staticmethod
    def parse_response(text: str) -> Optional[LLMResponse]:
        """
        Parse LLM response into validated structure
        
        Args:
            text: Raw response text
            
        Returns:
            LLMResponse object or None if invalid
        """
        # Extract JSON
        json_str = SchemaValidator.extract_json(text)
        if not json_str:
            console.log("[yellow]Could not extract JSON from response")
            return None
        
        # Parse JSON
        try:
            data = orjson.loads(json_str)
        except Exception as e:
            console.log(f"[yellow]Failed to parse JSON: {e}")
            return None
        
        # Validate and create model
        try:
            response = LLMResponse(**data)
            return response
        except Exception as e:
            console.log(f"[yellow]Response does not match schema: {e}")
            return None
    
    @staticmethod
    def validate_structure(data: Dict[str, Any]) -> bool:
        """
        Validate that data has required structure
        
        Args:
            data: Parsed JSON data
            
        Returns:
            True if valid
        """
        required_keys = ['subdomains', 'endpoints', 'rationale']
        
        # Check all required keys present
        for key in required_keys:
            if key not in data:
                return False
        
        # Check types
        if not isinstance(data['subdomains'], list):
            return False
        if not isinstance(data['endpoints'], list):
            return False
        if not isinstance(data['rationale'], list):
            return False
        
        # Check subdomain items are strings
        if not all(isinstance(s, str) for s in data['subdomains']):
            return False
        
        # Check endpoint items are strings
        if not all(isinstance(e, str) for e in data['endpoints']):
            return False
        
        # Check rationale items are dicts with required keys
        for item in data['rationale']:
            if not isinstance(item, dict):
                return False
            if 'item' not in item or 'why' not in item:
                return False
        
        return True
