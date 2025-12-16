# Quick Start Guide

## Initial Setup (One-time)

### 1. Verify Setup
```bash
source .venv/bin/activate
python setup_check.py
```

This will check:
- Environment variables are configured
- GCP authentication is working
- LLM is accessible

### 2. Authenticate with GCP (if needed)
```bash
gcloud auth application-default login
gcloud config set project sq-enginelab-unmanaged
```

## Daily Usage

### Option 1: Using the wrapper script
```bash
# Pull findings from Pub/Sub
./scc pull --max-messages 10

# Pull findings directly from SCC API (RECOMMENDED)
./scc pull-scc --max-results 100

# Pull findings from GCS bucket (if using exports)
./scc pull-gcs --bucket my-scc-bucket

# Process findings (generate reports)
./scc process --limit 5

# List all findings
./scc list

# View a specific finding
./scc view <finding-id>

# Run continuously (pull and process automatically)
./scc run --pull-interval 60 --process-interval 30
```

### Option 2: Direct Python commands
```bash
source .venv/bin/activate

python main.py pull --max-messages 10
python main.py process --limit 5
python main.py list
python main.py view <finding-id>
python main.py run
```

## Typical Workflow

### One-time Processing
```bash
# 1. Pull new findings (choose ONE method):

# Option A: Direct from SCC API (RECOMMENDED - immediate results)
./scc pull-scc --max-results 50

# Option B: From GCS bucket (if you have exports configured)
./scc pull-gcs --bucket my-bucket --prefix scc-exports/

# Option C: From Pub/Sub (if messages are available)
./scc pull --max-messages 20

# 2. Generate reports for all unprocessed findings
./scc process --limit 20

# 3. View the findings
./scc list

# 4. View a specific finding and its report
./scc view <finding-id>
```

### Continuous Processing (Recommended)
```bash
# This will run continuously:
# - Pull findings every 60 seconds
# - Process findings every 30 seconds
./scc run

# Press Ctrl+C to stop
```

## Environment Variables

The `.env` file contains:

```bash
GCP_PROJECT_ID=sq-enginelab-unmanaged
PUBSUB_SUBSCRIPTION_ID=scc-export-subscription
PUBSUB_TOPIC_ID=scc-export-topic-1
LLM_BASE_URL=http://10.0.0.10:6942/v1
LLM_MODEL=GPT-OSS-20B-GLM-MOE
DATABASE_PATH=./scc_findings.db
```

## Database Location

All findings and reports are stored in `./scc_findings.db`

You can view the database directly:
```bash
sqlite3 scc_findings.db
.tables
.schema findings
.schema reports
```

## Troubleshooting

### "No findings found"
- Check that SCC exports are configured in GCP
- Verify the Pub/Sub topic has messages: `gcloud pubsub topics list`
- Try pulling with: `./scc pull --max-messages 50`

### "LLM connection failed"
- Verify LLM is running: `curl http://10.0.0.10:6942/v1/models`
- Check firewall rules
- Verify LLM_BASE_URL in `.env`

### "GCP authentication failed"
- Run: `gcloud auth application-default login`
- Verify project: `gcloud config get-value project`

## Example Output

### Pull Command
```
Setting up SCC Processor...
✓ Database connected
✓ Pub/Sub subscription ready
Pulling up to 10 messages...
New finding: PUBLIC_IP_ADDRESS (MEDIUM)
New finding: OPEN_FIREWALL (HIGH)
Pulled 2 messages
✓ Cleaned up resources
```

### Process Command
```
Setting up SCC Processor...
✓ Database connected
✓ Pub/Sub subscription ready
Processing 2 findings...
⠋ Processing OPEN_FIREWALL...
✓ Generated report for: OPEN_FIREWALL
✓ Generated report for: PUBLIC_IP_ADDRESS
Processed 2 findings
✓ Cleaned up resources
```

### List Command
```
                           Security Findings
┏━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┓
┃ ID                 ┃ Category         ┃ Severity ┃ State   ┃ Processed ┃ Received            ┃
┡━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━┩
│ 123456789012345678 │ OPEN_FIREWALL    │ HIGH     │ ACTIVE  │ ✓         │ 2025-12-16 12:30:15 │
│ 987654321098765432 │ PUBLIC_IP_ADDRES │ MEDIUM   │ ACTIVE  │ ✓         │ 2025-12-16 12:30:20 │
└────────────────────┴──────────────────┴──────────┴─────────┴───────────┴─────────────────────┘
```

## Next Steps

1. Configure SCC exports in GCP (if not already done)
2. Run `./scc run` to start continuous processing
3. Set up a systemd service for production deployment (see README.md)
4. Monitor the database for trends and patterns
5. Customize report generation in `llm_client.py` if needed
