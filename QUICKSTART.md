# Quick Start Guide

## Prerequisites Checklist

### 1. Install Reconnaissance Tools

```bash
# Install pdtm (ProjectDiscovery Tool Manager)
go install -v github.com/projectdiscovery/pdtm/cmd/pdtm@latest

# Install required tools
pdtm -install subfinder
pdtm -install amass  
pdtm -install httpx
pdtm -install katana
pdtm -install gau
pdtm -install waybackurls

# Verify installations
which subfinder amass httpx katana gau waybackurls
```

### 2. Set Up Ollama (on Windows Host)

```powershell
# Download and install from ollama.ai
# Then pull a model:
ollama pull llama3.2:3b

# Verify it's running
ollama list
```

### 3. Find Windows Host IP from WSL

```bash
# From WSL terminal:
ip route show | grep -i default | awk '{ print $3}'

# Note this IP (e.g., 172.24.64.1)
# Test connectivity:
curl http://172.24.64.1:11434/api/tags
```

### 4. Install AI_Recon

```bash
# Clone/navigate to project
cd ai_recon_project

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install the package
pip install -e .

# Verify installation
ai-recon version
```

## Your First Scan

### Test Configuration

```bash
# Check everything is working
ai-recon check
```

Expected output:
```
✓ subfinder: Installed
✓ httpx: Installed
✓ Ollama: Connected at http://172.24.64.1:11434
```

### Run a Basic Scan

```bash
# Start with a small, known domain
ai-recon run hackerone.com
```

This will:
1. Discover subdomains using subfinder + amass
2. Probe for live hosts with httpx
3. Find endpoints with katana, gau, waybackurls
4. Analyze patterns with LLM
5. Validate LLM suggestions
6. Generate report in `runs/hackerone.com/<timestamp>/`

### View Results

```bash
# Find your run directory
ls -la runs/hackerone.com/

# View the report
cat runs/hackerone.com/*/report/report.md

# Or open in browser
xdg-open runs/hackerone.com/*/report/report.md
```

## Common Usage Patterns

### 1. Quick Baseline Only (No LLM)

```bash
ai-recon run example.com --baseline-only
```

Use when you just want traditional recon without AI analysis.

### 2. Use a Better Model

```bash
# First pull the model on Windows:
ollama pull llama3.1:8b

# Then use it:
ai-recon run example.com --model llama3.1:8b
```

### 3. Aggressive Scan

```bash
ai-recon run example.com \
  --model llama3.1:8b \
  --multi-pass 5 \
  --max-subdomains 500 \
  --max-endpoints 500 \
  --concurrency 100
```

### 4. Custom Ollama URL

```bash
# If your Windows IP is different:
ai-recon run example.com --ollama-url http://192.168.1.100:11434
```

## Understanding the Output

### Directory Structure

```
runs/example.com/20240128_143022/
├── baseline/           # Traditional recon results
│   ├── subdomains.txt
│   ├── active_hosts.jsonl
│   └── endpoints.jsonl
├── llm/               # AI analysis
│   ├── summary.json   # What the AI learned
│   └── candidates.json # What the AI suggested
├── validated/         # Confirmed findings
│   ├── validated_hosts.jsonl
│   └── validated_endpoints.jsonl
└── report/            # Final results
    ├── report.json
    └── report.md
```

### Key Metrics

- **Precision**: What % of LLM suggestions were valid?
- **New Findings**: Assets found ONLY by the LLM (not in baseline)
- **Probes per Valid**: Efficiency metric

### What to Look For

1. **New Subdomains**: Check `validated/validated_hosts.jsonl`
2. **New Endpoints**: Check `validated/validated_endpoints.jsonl`
3. **Summary Report**: Read `report/report.md`

## Troubleshooting

### "No tools found"

```bash
# Check PATH
echo $PATH | grep go/bin

# Add to ~/.bashrc if missing:
export PATH=$PATH:~/go/bin

# Reload
source ~/.bashrc
```

### "Cannot connect to Ollama"

```bash
# Verify Ollama is running on Windows
curl http://172.24.64.1:11434/api/tags

# If connection refused:
# 1. Check Windows Firewall
# 2. Verify Ollama service is running
# 3. Try: ollama serve (in Windows PowerShell)
```

### "Invalid JSON from LLM"

```bash
# Try a model better at JSON:
ollama pull qwen2.5:7b
ai-recon run example.com --model qwen2.5:7b
```

### "No subdomains found"

- Check if domain has DNS records: `dig example.com`
- Try a well-known domain first: `ai-recon run google.com --baseline-only`
- Verify subfinder works: `subfinder -d example.com`

## Tips for Success

1. **Start Small**: Test with `--baseline-only` first
2. **Use Good Models**: llama3.1:8b or qwen2.5:7b > llama3.2:3b
3. **Check Reports**: The markdown report is very readable
4. **Iterate**: If LLM suggestions are off, adjust temperature/model
5. **Be Patient**: Large domains can take 10-30 minutes

## Next Steps

- Read the full README.md for advanced options
- Check the spec in AI_RECON_SPEC.json
- Explore different models and parameters
- Contribute improvements!

## Getting Help

If something isn't working:

1. Run `ai-recon check` to verify setup
2. Check the logs in the console output
3. Review the config.json in your run directory
4. Try with a simpler domain first

Happy hunting! 🎯
