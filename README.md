# SCC Processor

> **AI-Powered Security Remediation for Google Cloud Platform**

Automatically pull findings from GCP Security Command Center, store them locally, and generate detailed remediation reports using Large Language Models.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

## 🚀 Features

- **📥 Three Pull Methods**: Direct API, GCS exports, or Pub/Sub streaming
- **🤖 AI-Powered Reports**: Generate comprehensive remediation guides using LLMs
- **💾 Local Storage**: SQLite database for tracking findings and reports
- **🎨 Beautiful CLI**: Rich terminal interface with tables and progress bars
- **🔍 Advanced Filtering**: Query findings by severity, state, time, category, and more
- **🔄 Continuous Mode**: Automated monitoring and processing

## ⚡ Quick Start

```bash
# 1. Clone and install
git clone https://github.com/yourusername/scc-processor.git
cd scc-processor
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Edit .env with your GCP project and LLM settings

# 3. Authenticate with GCP
gcloud auth application-default login

# 4. Pull findings and generate reports
./scc pull-scc --max-results 50
./scc process --limit 10
./scc list
```

## 📖 Documentation

- **[Quick Start Guide](QUICKSTART.md)** - Get up and running in 5 minutes
- **[Pull Methods](PULL_METHODS.md)** - Comprehensive guide to all three data sources

## 🔌 Pull Methods

### 1. SCC API (⭐ Recommended)
Direct access to Security Command Center - instant results, no setup required.
```bash
./scc pull-scc --max-results 100
```

### 2. GCS Bucket Exports
Read from Cloud Storage exports - great for batch processing.
```bash
./scc pull-gcs --bucket my-exports
```

### 3. Pub/Sub Streaming
Real-time updates via Pub/Sub messages.
```bash
./scc pull --max-messages 10
```

## 💻 Usage Examples

```bash
# Pull high severity findings
./scc pull-scc --filter 'severity="HIGH"' --max-results 50

# Generate remediation reports
./scc process --limit 10

# List findings
./scc list

# View specific finding with report
./scc view <finding-id>

# Continuous monitoring
./scc run
```

## ⚙️ Configuration

### Required Settings
```bash
GCP_PROJECT_ID=your-project-id    # Your GCP project
LLM_BASE_URL=http://localhost:11434/v1  # LLM endpoint
LLM_MODEL=llama3                   # Model name
```

### Supported LLM Providers
- **Local**: Ollama, LM Studio, vLLM
- **Cloud**: OpenAI, Anthropic, Azure OpenAI
- **Any OpenAI-compatible API**

## 🏗️ Architecture

```
GCP SCC → [API/GCS/PubSub] → Processor → SQLite + LLM → Reports
```

### Components
- **`main.py`** - CLI interface
- **`processor.py`** - Main orchestration
- **`database.py`** - SQLite storage
- **`scc_client.py`** - SCC API integration
- **`gcs_client.py`** - GCS bucket reader
- **`pubsub_client.py`** - Pub/Sub subscriber
- **`llm_client.py`** - LLM report generation

## 🔒 Security

- ✅ `.env` excluded from git
- ✅ Minimal GCP permissions required
- ✅ No secrets in code
- ✅ Read-only access to SCC

### Required GCP Roles
- `roles/securitycenter.findingsViewer` (required)
- `roles/storage.objectViewer` (if using GCS)
- `roles/pubsub.subscriber` (if using Pub/Sub)

## 🤝 Contributing

Contributions welcome! Areas of interest:
- Additional LLM provider support
- Web dashboard
- Export to PDF/HTML
- Multi-cloud support (AWS, Azure)
- Docker/Kubernetes deployment

## 📝 License

MIT License - see [LICENSE](LICENSE) for details.

## 🙏 Acknowledgments

Built with:
- Google Cloud Security Command Center
- OpenAI API standard
- Rich terminal library

---

**Built with ❤️ for cloud security teams**
