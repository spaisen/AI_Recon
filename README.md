# AI_Recon

**LLM-assisted reconnaissance pipeline using local Ollama + best-in-class recon tooling**

AI_Recon performs baseline reconnaissance (subdomains + live hosts + endpoints) using traditional tools, then uses a local LLM to intelligently suggest additional high-likelihood assets based on observed patterns. All suggestions are safely validated before reporting.

## Features

- **Baseline Reconnaissance**: Uses subfinder, amass, httpx, katana, gau, waybackurls
- **LLM Intelligence**: Local Ollama models analyze patterns and suggest likely assets
- **Safe Validation**: All LLM suggestions are validated through DNS + HTTP probing
- **Scope Enforcement**: Strict domain boundaries prevent out-of-scope enumeration
- **Multi-Pass Generation**: Runs LLM multiple times with different temperatures for diversity
- **Comprehensive Reporting**: JSON + Markdown reports with clear metrics

## Architecture

```
Baseline Recon → Pattern Analysis → LLM Generation → Validation → Reporting
     ↓                 ↓                  ↓              ↓           ↓
  Tools          Fingerprints        Candidates      Probing      Metrics
```

## Requirements

### System Requirements
- **OS**: WSL Ubuntu (or native Linux)
- **Python**: 3.10+
- **Ollama**: Running on Windows host (accessible from WSL)

### Reconnaissance Tools
Install via [pdtm](https://github.com/projectdiscovery/pdtm):

```bash
# Install pdtm
go install -v github.com/projectdiscovery/pdtm/cmd/pdtm@latest

# Install tools
pdtm -install subfinder
pdtm -install amass
pdtm -install httpx
pdtm -install katana
pdtm -install gau
pdtm -install waybackurls
```

Or install manually via your package manager.

### Ollama Setup

1. **Install Ollama on Windows**: Download from [ollama.ai](https://ollama.ai)

2. **Pull a model**:
```powershell
ollama pull llama3.2:3b
# Or for better quality:
ollama pull llama3.1:8b
ollama pull qwen2.5:7b
```

3. **Find Windows host IP from WSL**:
```bash
ip route show | grep -i default | awk '{ print $3}'
# Example output: 172.24.64.1
```

4. **Test connectivity**:
```bash
curl http://172.24.64.1:11434/api/tags
```

## Installation

```bash
# Clone the repository
cd ai_recon_project

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install the package
pip install -e .
```

## Usage

### Quick Start

```bash
# Basic scan
ai-recon run example.com

# Specify model
ai-recon run example.com --model llama3.1:8b

# Custom Ollama URL
ai-recon run example.com --ollama-url http://192.168.1.100:11434

# Baseline only (no LLM)
ai-recon run example.com --baseline-only
```

### Advanced Usage

```bash
# Full control
ai-recon run example.com \
  --model qwen2.5:7b \
  --multi-pass 5 \
  --temperature 0.35 \
  --max-subdomains 300 \
  --max-endpoints 300 \
  --concurrency 80 \
  --http-timeout 15
```

### Command Reference

```bash
# Run full pipeline
ai-recon run <domain> [OPTIONS]

# Check configuration and tools
ai-recon check

# Show version
ai-recon version

# Baseline only (skip LLM)
ai-recon baseline <domain>
```

### Options

| Option | Default | Description |
|--------|---------|-------------|
| `--model, -m` | `llama3.2:3b` | Ollama model to use |
| `--ollama-url` | Auto-detect | Ollama API URL |
| `--multi-pass` | `3` | Number of LLM generation passes |
| `--temperature` | `0.3` | LLM sampling temperature |
| `--max-subdomains` | `250` | Max subdomain candidates |
| `--max-endpoints` | `250` | Max endpoint candidates |
| `--concurrency` | `60` | Concurrent HTTP requests |
| `--http-timeout` | `10` | HTTP timeout (seconds) |
| `--dns-timeout` | `5` | DNS timeout (seconds) |
| `--baseline-only` | `false` | Skip LLM phase |
| `--no-llm` | `false` | Disable LLM generation |
| `--tools` | Auto-detect | Tools to use (comma-separated) |

## Output Structure

Each run creates a timestamped directory:

```
runs/example.com/20240128_143022/
├── config.json                      # Run configuration
├── baseline/
│   ├── subdomains.txt              # Discovered subdomains
│   ├── active_hosts.jsonl          # Live HTTP/HTTPS hosts
│   ├── fingerprints.jsonl          # Technology fingerprints
│   └── endpoints.jsonl             # Discovered endpoints
├── llm/
│   ├── summary.json                # Pattern analysis
│   └── candidates.json             # LLM suggestions
├── validated/
│   ├── validated_hosts.jsonl       # Validated subdomains
│   └── validated_endpoints.jsonl   # Validated endpoints
└── report/
    ├── report.json                 # Structured results
    └── report.md                   # Human-readable report
```

## Example Report

```markdown
# AI_Recon Report

## Run Summary
- **Domain:** example.com
- **Duration:** 245.3 seconds
- **LLM Model:** llama3.1:8b

## Baseline Results
| Metric | Count |
|--------|-------|
| Subdomains Discovered | 47 |
| Active Hosts | 32 |
| Endpoints Found | 289 |

## LLM Analysis
| Metric | Count |
|--------|-------|
| Subdomains Suggested | 85 |
| Endpoints Suggested | 142 |
| Subdomains Validated | 12 |
| Endpoints Validated | 34 |

## New Findings (LLM-Discovered)
### New Subdomains (12)
- `api-staging.example.com`
- `metrics.example.com`
- `internal-admin.example.com`
...

## Performance Metrics
- **Precision:** 20.3% (validated / suggested)
- **Probes per Valid Finding:** 4.9
- **Total New Assets Found:** 46
```

## How It Works

### 1. Baseline Reconnaissance

Uses industry-standard tools:
- **subfinder** + **amass**: Subdomain enumeration
- **httpx**: HTTP/HTTPS probing with technology detection
- **katana** + **gau** + **waybackurls**: Endpoint discovery

### 2. Pattern Analysis

Analyzes baseline data to extract:
- Subdomain label patterns (api, dev, staging, etc.)
- Common technologies and web servers
- API versioning patterns (v1, v2, etc.)
- Path prefixes and file extensions

### 3. LLM Generation

Ollama generates candidates based on patterns:
- Uses **multi-pass** strategy with varying temperatures
- Strict **JSON schema** validation
- **Frequency counting** across passes for confidence
- **Scope filtering** to stay within target domain

### 4. Safe Validation

All suggestions are validated:
- **DNS resolution** to check if subdomain exists
- **HTTP probing** to verify accessibility
- **Rate limiting** to avoid overwhelming targets
- **Async I/O** for efficiency

### 5. Reporting

Reports clearly show:
- What the LLM suggested
- What was validated
- What is **new** (not in baseline)
- Efficiency metrics (precision, probes-per-valid)

## Configuration Tips

### Model Selection

| Model | Size | Speed | Quality | Use Case |
|-------|------|-------|---------|----------|
| `llama3.2:3b` | 3B | Fast | Good | Quick scans |
| `llama3.1:8b` | 8B | Medium | Better | Balanced |
| `qwen2.5:7b` | 7B | Medium | Excellent | Best JSON output |
| `mistral:7b` | 7B | Medium | Good | Alternative |

### Performance Tuning

For **faster scans**:
```bash
ai-recon run example.com \
  --model llama3.2:3b \
  --multi-pass 2 \
  --concurrency 100
```

For **higher quality**:
```bash
ai-recon run example.com \
  --model qwen2.5:7b \
  --multi-pass 5 \
  --temperature 0.4 \
  --max-subdomains 500
```

## Troubleshooting

### Ollama Connection Issues

```bash
# Check if Ollama is running on Windows
curl http://172.24.64.1:11434/api/tags

# If failed, check Windows IP from WSL
ip route show | grep default

# Test with explicit URL
ai-recon run example.com --ollama-url http://<your-ip>:11434
```

### Missing Tools

```bash
# Check what's installed
ai-recon check

# Install missing tools
pdtm -install <tool-name>
```

### No Subdomains Found

- Check if domain has public DNS records
- Try with a well-known domain first (e.g., `example.com`)
- Ensure tools are properly installed

### Invalid JSON from LLM

- Try a different model (qwen2.5:7b is best for JSON)
- Lower temperature (--temperature 0.2)
- Check Ollama logs on Windows

## Ethics & Responsible Use

⚠️ **Important:**
- Only scan domains you **own** or have **explicit permission** to test
- Respect `robots.txt` and rate limits
- AI_Recon enforces strict scope boundaries
- All validation uses safe, non-exploitative probing
- No brute-forcing or exploitation attempts

## Contributing

Contributions welcome! Areas of interest:
- Additional tool integrations
- Better LLM prompts
- Performance optimizations
- Output formats (CSV, etc.)

## License

MIT License - see LICENSE file

## Acknowledgments

Built on top of:
- [ProjectDiscovery](https://projectdiscovery.io/) tools
- [Ollama](https://ollama.ai/) for local LLM inference
- The amazing security community

---

**Happy hunting! 🎯**
