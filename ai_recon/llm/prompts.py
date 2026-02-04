"""
Prompt templates for LLM generation
"""

import orjson
from typing import Dict, Any


SYSTEM_PROMPT = """You are a reconnaissance assistant specializing in cybersecurity asset discovery. Your task is to analyze reconnaissance data and suggest additional likely assets that might exist based on observed patterns.

Output ONLY valid JSON matching the provided schema. Do not include markdown formatting, code blocks, or explanatory text - just the raw JSON object.

Be creative but realistic. Suggest assets that follow established naming conventions and technology patterns observed in the baseline data."""


def build_generation_prompt(
    domain: str,
    summary: Dict[str, Any],
    max_subdomains: int,
    max_endpoints: int,
    schema: Dict[str, Any]
) -> str:
    """
    Build prompt for candidate generation
    
    Args:
        domain: Target domain
        summary: Reconnaissance summary
        max_subdomains: Maximum subdomains to suggest
        max_endpoints: Maximum endpoints to suggest
        schema: JSON schema for output
        
    Returns:
        Formatted prompt
    """
    summary_json = orjson.dumps(summary, option=orjson.OPT_INDENT_2).decode('utf-8')
    schema_json = orjson.dumps(schema, option=orjson.OPT_INDENT_2).decode('utf-8')
    
    prompt = f"""You will receive a reconnaissance summary for the domain: {domain}

TASK:
Propose likely additional subdomains and endpoints that fit the observed naming patterns and technology stack.

RULES:
1. Subdomains MUST be full domain names ending with "{domain}" (e.g., "api.{domain}", "staging.{domain}")
2. Subdomains should use realistic service/environment/region labels observed in the summary
3. Endpoints MUST be URL paths ONLY starting with "/" (e.g., "/health", "/api/v1/status")
   - DO NOT include domain names in endpoint paths
   - Good examples: "/health", "/admin", "/api/v2/docs"
   - Bad examples: "/health/{domain}", "https://api.{domain}/health"
   - Suggest paths like: /health, /status, /ping, /metrics, /swagger, /docs, /api-docs, /graphql, /admin, /dashboard
   - Include API versioned paths if patterns observed (e.g., /api/v2/health)
4. Output ONLY valid JSON - no markdown, no explanation, no code blocks
5. Suggest up to {max_subdomains} subdomains and {max_endpoints} endpoints

RECONNAISSANCE SUMMARY:
{summary_json}

REQUIRED OUTPUT SCHEMA:
{schema_json}

Generate the JSON output now:"""
    
    return prompt


def build_fix_json_prompt(
    invalid_output: str,
    schema: Dict[str, Any]
) -> str:
    """
    Build prompt to fix invalid JSON output
    
    Args:
        invalid_output: The invalid JSON that was generated
        schema: Expected schema
        
    Returns:
        Prompt to fix the JSON
    """
    schema_json = orjson.dumps(schema, option=orjson.OPT_INDENT_2).decode('utf-8')
    
    prompt = f"""Your previous output was invalid or did not match the required schema.

Please return ONLY the corrected JSON output. No markdown, no explanation, just the raw JSON.

INVALID OUTPUT:
{invalid_output}

REQUIRED SCHEMA:
{schema_json}

Corrected JSON:"""
    
    return prompt


# JSON Schema for LLM output
LLM_OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["subdomains", "endpoints", "rationale"],
    "properties": {
        "subdomains": {
            "type": "array",
            "items": {"type": "string"},
            "description": "List of suggested subdomain FQDNs"
        },
        "endpoints": {
            "type": "array",
            "items": {"type": "string"},
            "description": "List of suggested endpoint URLs"
        },
        "rationale": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["item", "why"],
                "properties": {
                    "item": {"type": "string", "description": "The suggested subdomain or endpoint"},
                    "why": {"type": "string", "description": "Brief explanation of why this is likely"}
                }
            },
            "description": "Optional rationale for key suggestions"
        }
    }
}
