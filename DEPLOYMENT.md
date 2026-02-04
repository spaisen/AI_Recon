# AI_Recon - Complete Deployment Guide

## 📦 What You Have

A production-ready LLM-assisted reconnaissance pipeline with:

- **25 Python modules** organized into logical packages
- **Complete CLI** with Typer for easy command-line usage
- **LLM integration** with local Ollama (no cloud dependencies)
- **6 recon tools** integration (subfinder, amass, httpx, katana, gau, waybackurls)
- **Async validation** for efficient candidate probing
- **Rich reporting** in JSON and Markdown formats
- **Comprehensive documentation** and examples

## 🚀 Installation Steps

### Step 1: Extract the Project

```bash
# If you have the tar.gz archive:
tar -xzf ai_recon_complete.tar.gz
cd ai_recon_project

# Or if you have the directory directly:
cd ai_recon_project
```

### Step 2: Install System Dependencies

#### Install Go (if not already installed)

```bash
# Download and install Go
wget https://go.dev/dl/go1.21.5.linux-amd64.tar.gz
sudo tar -C /usr/local -xzf go1.21.5.linux-amd64.tar.gz

# Add to PATH (add to ~/.bashrc for persistence)
export PATH=$PATH:/usr/local/go/bin:$HOME/go/bin
```

#### Install Reconnaissance Tools

```bash
# Install pdtm (ProjectDiscovery Tool Manager)
go install -v github.com/projectdiscovery/pdtm/cmd/pdtm@latest

# Install all required tools
pdtm -install subfinder
pdtm -install amass
pdtm -install httpx
pdtm -install katana
pdtm -install gau
pdtm -install waybackurls

# Verify installations
which subfinder amass httpx katana gau waybackurls
```

### Step 3: Set Up Ollama (Windows Host)

#### On Windows:

1. Download Ollama from https://ollama.ai
2. Install and run it
3. Pull a model:

```powershell
ollama pull llama3.2:3b

# For better quality (recommended):
ollama pull llama3.1:8b

# Or for best JSON output:
ollama pull qwen2.5:7b
```

#### Find Windows IP from WSL:

```bash
# Get your Windows host IP
ip route show | grep -i default | awk '{ print $3}'

# Test connectivity (replace with your IP)
curl http://172.24.64.1:11434/api/tags

# If successful, you should see JSON with available models
```

### Step 4: Install Python Dependencies

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt

# Install AI_Recon as editable package
pip install -e .
```

### Step 5: Verify Installation

```bash
# Check version
ai-recon version

# Check configuration
ai-recon check
```

Expected output from `ai-recon check`:
```
✓ subfinder: Installed
✓ amass: Installed
✓ httpx: Installed
✓ katana: Installed
✓ gau: Installed
✓ waybackurls: Installed
✓ Ollama: Connected at http://172.24.64.1:11434
  Available models: llama3.2:3b, llama3.1:8b
```

## 🎯 Quick Start

### Your First Scan

```bash
# Run a basic scan
ai-recon run example.com

# Or specify your Ollama URL and model
ai-recon run example.com \
  --ollama-url http://172.24.64.1:11434 \
  --model llama3.1:8b
```

### Understanding the Output

After running, check your results:

```bash
# List your runs
ls -la runs/example.com/

# View the latest report
cat runs/example.com/*/report/report.md

# Check JSON output
cat runs/example.com/*/report/report.json
```

## 📊 Project Structure

```
ai_recon_project/
├── ai_recon/                    # Main package
│   ├── __init__.py
│   ├── cli.py                   # CLI interface (Typer)
│   ├── config.py                # Configuration management
│   ├── models.py                # Pydantic data models
│   ├── scope.py                 # Scope validation
│   ├── storage.py               # File I/O handling
│   ├── tooling.py               # External tool wrappers
│   ├── utils.py                 # Utility functions
│   ├── pipeline.py              # Main orchestrator
│   ├── reporting.py             # Report generation
│   │
│   ├── recon/                   # Reconnaissance modules
│   │   ├── subdomains.py        # Subdomain enumeration
│   │   ├── probe.py             # HTTP/HTTPS probing
│   │   ├── endpoints.py         # Endpoint discovery
│   │   └── fingerprint.py       # Pattern analysis
│   │
│   ├── llm/                     # LLM integration
│   │   ├── ollama_client.py     # Ollama API client
│   │   ├── prompts.py           # Prompt templates
│   │   ├── schema.py            # JSON validation
│   │   └── generator.py         # Candidate generation
│   │
│   └── validate/                # Validation modules
│       ├── validate_hosts.py    # Subdomain validation
│       └── validate_endpoints.py # Endpoint validation
│
├── examples/                    # Example outputs
│   └── EXAMPLE_REPORT.md
├── README.md                    # Full documentation
├── QUICKSTART.md                # Quick start guide
├── requirements.txt             # Python dependencies
├── setup.py                     # Package setup
└── .gitignore
```

## 🔧 Configuration Options

### Environment Variables (Optional)

```bash
# Set custom Ollama URL
export OLLAMA_URL=http://192.168.1.100:11434

# Or specify per-run
ai-recon run example.com --ollama-url http://192.168.1.100:11434
```

### Common Command Patterns

```bash
# Baseline only (no LLM)
ai-recon run example.com --baseline-only

# Custom model
ai-recon run example.com --model qwen2.5:7b

# High-quality scan
ai-recon run example.com \
  --model llama3.1:8b \
  --multi-pass 5 \
  --max-subdomains 500 \
  --temperature 0.35

# Fast scan
ai-recon run example.com \
  --model llama3.2:3b \
  --multi-pass 2 \
  --concurrency 100

# Disable LLM entirely
ai-recon run example.com --no-llm
```

## 📝 Usage Examples

### Example 1: Standard Reconnaissance

```bash
ai-recon run hackerone.com
```

Output location: `runs/hackerone.com/<timestamp>/`

### Example 2: With Better Model

```bash
ai-recon run bugcrowd.com --model llama3.1:8b
```

### Example 3: Aggressive Scan

```bash
ai-recon run tesla.com \
  --model qwen2.5:7b \
  --multi-pass 5 \
  --max-subdomains 500 \
  --max-endpoints 500 \
  --concurrency 80
```

### Example 4: Baseline Only (Traditional Recon)

```bash
ai-recon baseline microsoft.com
```

## 🐛 Troubleshooting

### Issue: "No tools found"

**Solution:**
```bash
# Add Go bin to PATH
echo 'export PATH=$PATH:$HOME/go/bin' >> ~/.bashrc
source ~/.bashrc

# Verify
which subfinder
```

### Issue: "Cannot connect to Ollama"

**Solution:**
```bash
# 1. Check if Ollama is running on Windows
# Open PowerShell and run:
ollama serve

# 2. Find correct IP from WSL
ip route show | grep default

# 3. Test connection
curl http://<your-ip>:11434/api/tags

# 4. If firewall issue, allow port 11434 in Windows Firewall
```

### Issue: "Invalid JSON from LLM"

**Solution:**
```bash
# Use a model better at structured output
ollama pull qwen2.5:7b
ai-recon run example.com --model qwen2.5:7b --temperature 0.2
```

### Issue: "No subdomains found"

**Solution:**
```bash
# Test with a known domain
ai-recon run google.com --baseline-only

# Check if subfinder works directly
subfinder -d example.com

# Verify DNS
dig example.com
```

## 🔒 Security & Ethics

**IMPORTANT:**

1. ✅ Only scan domains you OWN or have EXPLICIT PERMISSION to test
2. ✅ Respect robots.txt and rate limits
3. ✅ Use for authorized security testing only
4. ❌ Never use for unauthorized reconnaissance
5. ❌ Never use for malicious purposes

The tool enforces strict scope boundaries and uses non-exploitative validation methods.

## 📈 Performance Tips

### Model Selection

| Model | RAM | Speed | Quality | Best For |
|-------|-----|-------|---------|----------|
| llama3.2:3b | 2GB | Fast | Good | Quick scans |
| llama3.1:8b | 5GB | Medium | Better | Balanced |
| qwen2.5:7b | 4.5GB | Medium | Best | Production |

### Tuning Parameters

For **speed**:
- Lower `--multi-pass` (2-3)
- Increase `--concurrency` (100+)
- Use smaller model

For **quality**:
- Higher `--multi-pass` (5+)
- Better model (qwen2.5:7b)
- Higher `--max-subdomains` and `--max-endpoints`

## 📚 Additional Resources

- **Full README**: See README.md for complete documentation
- **Quick Start**: See QUICKSTART.md for step-by-step guide
- **Example Report**: See examples/EXAMPLE_REPORT.md
- **Code Documentation**: All modules have detailed docstrings

## 🤝 Support

If you encounter issues:

1. Run `ai-recon check` to verify setup
2. Check the console output for error messages
3. Review the config.json in your run directory
4. Try with `--baseline-only` first to isolate issues
5. Test with a well-known domain (e.g., hackerone.com)

## 🎉 You're Ready!

You now have a complete, production-ready reconnaissance pipeline. Start with:

```bash
ai-recon check
ai-recon run example.com
```

Happy hunting! 🎯
