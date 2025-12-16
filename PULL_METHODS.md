# SCC Finding Pull Methods

This tool supports **three different methods** for pulling Security Command Center findings. Choose the one that best fits your use case.

## Quick Comparison

| Method | Speed | Setup | Use Case |
|--------|-------|-------|----------|
| **SCC API** | ⚡ Instant | ✅ Simple | **RECOMMENDED** - Direct access to all findings |
| **GCS Bucket** | 🚀 Fast | 🔧 Requires export setup | When you have existing exports configured |
| **Pub/Sub** | 🐌 Slow | 🔧 Requires export setup | Real-time streaming (advanced) |

---

## 1. SCC API (RECOMMENDED) ⭐

**Pull findings directly from the Security Command Center API.**

### Advantages
- ✅ Immediate results - no waiting for exports or messages
- ✅ Simple setup - just requires GCP authentication
- ✅ Can filter findings (by severity, state, time, etc.)
- ✅ Access to all findings across your organization/project
- ✅ No additional GCP configuration needed

### Usage

```bash
# Pull all active findings (default)
./scc pull-scc --max-results 100

# Pull high severity findings only
./scc pull-scc --filter 'severity="HIGH"' --max-results 50

# Pull recent findings (last 7 days)
./scc pull-scc --filter 'event_time >= "2025-12-09T00:00:00.000Z"'

# Pull specific categories
./scc pull-scc --filter 'category="PUBLIC_BUCKET_ACL"'

# Combine filters
./scc pull-scc --filter 'state="ACTIVE" AND severity="HIGH"' --max-results 20
```

### Configuration

In `.env`:
```bash
GCP_PROJECT_ID=sq-enginelab-unmanaged
# OR for organization-level access:
GCP_ORGANIZATION_ID=organizations/123456789
```

### Requirements
- `gcloud auth application-default login`
- `roles/securitycenter.findingsViewer` permission or higher

---

## 2. GCS Bucket Exports

**Read findings from Cloud Storage bucket exports.**

### Advantages
- ✅ Works well for batch processing
- ✅ Historical data access
- ✅ Can process offline
- ✅ Auto-discovery of buckets

### Usage

```bash
# Auto-discover bucket (recommended)
./scc pull-gcs

# Specify bucket explicitly
./scc pull-gcs --bucket my-scc-export-bucket

# With prefix/folder
./scc pull-gcs --bucket my-bucket --prefix scc-exports/2025/

# Limit number of files
./scc pull-gcs --bucket my-bucket --max-files 10
```

### Configuration

In `.env` (optional):
```bash
GCS_BUCKET_NAME=my-scc-export-bucket
GCS_PREFIX=scc-exports/
```

### Setup Requirements

1. **Create a GCS bucket:**
   ```bash
   gsutil mb -p sq-enginelab-unmanaged gs://sq-enginelab-scc-exports
   ```

2. **Configure SCC export to GCS:**
   - Go to Security Command Center → Settings → Continuous Exports
   - Create a new export to Cloud Storage
   - Select your bucket
   - Choose export format (JSON recommended)

3. **Grant permissions:**
   ```bash
   gsutil iam ch serviceAccount:YOUR_SERVICE_ACCOUNT@PROJECT.iam.gserviceaccount.com:objectViewer \
     gs://sq-enginelab-scc-exports
   ```

### Supported Formats
- JSON (`.json`)
- JSON Lines (`.jsonl`)

---

## 3. Pub/Sub

**Real-time streaming of findings via Pub/Sub messages.**

### Advantages
- ✅ Real-time updates
- ✅ Event-driven architecture
- ✅ Good for continuous monitoring

### Disadvantages
- ⚠️ Requires waiting for new findings
- ⚠️ May miss historical findings
- ⚠️ More complex setup

### Usage

```bash
# Pull up to 10 messages
./scc pull --max-messages 10

# Pull more messages
./scc pull --max-messages 50

# Continuous mode (pulls and processes automatically)
./scc run --pull-interval 60 --process-interval 30
```

### Configuration

In `.env`:
```bash
PUBSUB_TOPIC_ID=scc-export-topic-1
PUBSUB_SUBSCRIPTION_ID=scc-export-subscription
```

### Setup Requirements

1. **Create Pub/Sub topic:**
   ```bash
   gcloud pubsub topics create scc-export-topic-1 \
     --project=sq-enginelab-unmanaged
   ```

2. **Configure SCC export to Pub/Sub:**
   - Go to Security Command Center → Settings → Continuous Exports
   - Create a new export to Pub/Sub
   - Select or create a topic
   
3. **Create subscription (done automatically by tool):**
   The tool will create the subscription on first run.

4. **Grant permissions:**
   ```bash
   gcloud pubsub topics add-iam-policy-binding scc-export-topic-1 \
     --member=serviceAccount:YOUR_SERVICE_ACCOUNT@PROJECT.iam.gserviceaccount.com \
     --role=roles/pubsub.subscriber
   ```

---

## Which Method Should I Use?

### For Getting Started (RECOMMENDED)
```bash
# Just authenticate and pull directly from SCC API
gcloud auth application-default login
./scc pull-scc --max-results 50
./scc process
./scc list
```

### For Production Continuous Monitoring
1. Set up Pub/Sub export (one-time)
2. Run continuous mode:
   ```bash
   ./scc run
   ```

### For Bulk Historical Analysis
1. Set up GCS export (one-time)
2. Pull from bucket:
   ```bash
   ./scc pull-gcs --bucket my-bucket
   ./scc process --limit 100
   ```

---

## Filter Examples for SCC API

The `--filter` option supports powerful queries:

### By State
```bash
./scc pull-scc --filter 'state="ACTIVE"'
./scc pull-scc --filter 'state="INACTIVE"'
```

### By Severity
```bash
./scc pull-scc --filter 'severity="HIGH"'
./scc pull-scc --filter 'severity="CRITICAL"'
./scc pull-scc --filter 'severity="HIGH" OR severity="CRITICAL"'
```

### By Time
```bash
# Last 24 hours
./scc pull-scc --filter 'event_time >= "2025-12-15T08:00:00.000Z"'

# Between dates
./scc pull-scc --filter 'event_time >= "2025-12-01T00:00:00.000Z" AND event_time <= "2025-12-31T23:59:59.000Z"'
```

### By Category
```bash
./scc pull-scc --filter 'category="PUBLIC_BUCKET_ACL"'
./scc pull-scc --filter 'category="OPEN_FIREWALL"'
```

### By Resource
```bash
./scc pull-scc --filter 'resource_name:"my-project"'
./scc pull-scc --filter 'resource_name:"production"'
```

### Combined Filters
```bash
# Active high severity findings
./scc pull-scc --filter 'state="ACTIVE" AND severity="HIGH"'

# Recent critical findings
./scc pull-scc --filter 'severity="CRITICAL" AND event_time >= "2025-12-10T00:00:00.000Z"'

# Multiple categories
./scc pull-scc --filter 'category="PUBLIC_BUCKET_ACL" OR category="OPEN_FIREWALL"'
```

---

## Troubleshooting

### SCC API: "Permission denied"
- Run: `gcloud auth application-default login`
- Verify permissions: `gcloud projects get-iam-policy YOUR_PROJECT`
- Ensure you have `roles/securitycenter.findingsViewer`

### GCS: "Bucket not found"
- List buckets: `gsutil ls -p YOUR_PROJECT`
- Verify bucket name in `.env`
- Check permissions: `gsutil iam get gs://YOUR_BUCKET`

### Pub/Sub: "Subscription not found"
- The tool creates it automatically
- Verify topic exists: `gcloud pubsub topics list`
- Check export configuration in SCC settings

### "No findings found"
- For SCC API: Try without filters first
- For GCS: Check if exports are actually running
- For Pub/Sub: Wait for new findings (or use SCC API instead)

---

## Performance Notes

### SCC API
- ~1-2 seconds per 100 findings
- Rate limits: 60 requests per minute per project

### GCS
- Depends on file size and network speed
- Can process thousands of findings quickly if pre-exported

### Pub/Sub
- Real-time but depends on finding generation rate
- Typical: 0-10 findings per pull (depending on your environment)
