# Deployment Guide - MediaPipe Face Recognition

## Quick Reference

### For Local Development
```bash
cd ztna_files
cp .env.mediapipe.example .env.mediapipe
# Edit .env.mediapipe with your settings
python download_face_landmarker.py
python setup_mediapipe_tasks.py
python ztna.py
```

### For Production Deployment
```bash
# From your CI/CD pipeline or deployment script
git clone <repo>
cd ztna_files

# Option A: Use environment variables
export MEDIAPIPE_SIMILARITY_THRESHOLD=0.37
export MEDIAPIPE_EYE_AR_THRESHOLD=0.20
# ... other settings

# Option B: Create configuration from secrets
cp .env.mediapipe.example .env.mediapipe
# Populate from: AWS Secrets Manager, Azure Key Vault, HashiCorp Vault, etc.

pip install -r requirements-enterprise.txt
python download_face_landmarker.py
python ztna.py
```

---

## Directory Structure (Git)

```
ztna_files/
│
├─ Code Files (IN GIT ✅)
│  ├─ face_worker.py ........................ Real face detection
│  ├─ download_face_landmarker.py ......... Model downloader
│  ├─ setup_mediapipe_tasks.py .......... Setup verification
│  └─ [other implementation files]
│
├─ Configuration Templates (IN GIT ✅)
│  ├─ .env.mediapipe.example ............ Configuration template
│  ├─ .env.example ....................... Existing example
│  └─ .gitignore .......................... (updated: allows examples)
│
├─ Documentation (IN GIT ✅)
│  ├─ MEDIAPIPE_TASKS_GUIDE.md .......... Technical details
│  ├─ MEDIAPIPE_CONFIG_GUIDE.md ....... Tuning instructions
│  ├─ QUICK_START.md .................... Quick setup
│  └─ [other docs]
│
├─ Local Configuration (NOT IN GIT ❌)
│  ├─ .env.mediapipe ..................... Your actual config
│  ├─ .env.production .................... Your secrets
│  └─ [other .env.* files]
│
├─ Downloaded Models (NOT IN GIT ❌)
│  └─ models/
│     ├─ face_detection_yunet_2023mar.onnx (exists)
│     ├─ face_recognition_sface_2021dec.onnx (exists)
│     └─ face_landmarker.task (~11 MB, downloaded)
│
└─ Dependencies (NOT IN GIT ❌)
   └─ __pycache__/
      └─ *.pyc (Python bytecode)
```

---

## Deployment Scenarios

### Scenario 1: Individual Developer

**Goal**: Test locally with your own configuration

```bash
# 1. Clone
git clone <repo>
cd ztna_files

# 2. Create local configuration
cp .env.mediapipe.example .env.mediapipe

# 3. Edit with your preferences
nano .env.mediapipe
# Or use IDE: code .env.mediapipe

# 4. Install dependencies
pip install -r requirements-enterprise.txt

# 5. Download model
python download_face_landmarker.py

# 6. Verify setup
python setup_mediapipe_tasks.py

# 7. Run
python ztna.py

# 8. Never commit .env.mediapipe
# git status will show it untracked - that's correct
```

---

### Scenario 2: CI/CD Pipeline (GitHub Actions)

**Goal**: Deploy to staging/production automatically

**File: `.github/workflows/deploy.yml`**

```yaml
name: Deploy ZTNA

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  deploy:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        cd ztna_files
        pip install -r requirements-enterprise.txt
    
    - name: Create configuration
      run: |
        cd ztna_files
        cp .env.mediapipe.example .env.mediapipe
        
        # Populate from GitHub Secrets
        echo "MEDIAPIPE_SIMILARITY_THRESHOLD=${{ secrets.MEDIAPIPE_SIMILARITY_THRESHOLD }}" >> .env.mediapipe
        echo "MEDIAPIPE_EYE_AR_THRESHOLD=${{ secrets.MEDIAPIPE_EYE_AR_THRESHOLD }}" >> .env.mediapipe
        # ... other secrets
    
    - name: Download models
      run: |
        cd ztna_files
        python download_face_landmarker.py
    
    - name: Verify setup
      run: |
        cd ztna_files
        python setup_mediapipe_tasks.py
    
    - name: Deploy
      run: |
        cd ztna_files
        python ztna.py &
```

**GitHub Secrets to configure:**
```
MEDIAPIPE_SIMILARITY_THRESHOLD=0.37
MEDIAPIPE_EYE_AR_THRESHOLD=0.20
MEDIAPIPE_MIN_FACE_SIZE=100
MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE=5
MEDIAPIPE_VERIFICATION_MATCH_FRAMES=3
MEDIAPIPE_DEBUG_LOGGING=0
```

---

### Scenario 3: Docker Container

**Goal**: Deploy as a containerized service

**File: `ztna_files/Dockerfile`**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libsm6 libxext6 libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy code
COPY requirements-enterprise.txt .
RUN pip install -r requirements-enterprise.txt

COPY . .

# Download models
RUN python download_face_landmarker.py

# Configuration will be provided via:
# 1. Environment variables, or
# 2. .env.mediapipe mounted as volume, or
# 3. ConfigMap (Kubernetes)

ENTRYPOINT ["python", "ztna.py"]
```

**Run locally:**
```bash
docker build -t ztna:latest .
docker run -e MEDIAPIPE_SIMILARITY_THRESHOLD=0.37 ztna:latest
```

**Run with config file:**
```bash
docker run -v $(pwd)/.env.mediapipe:/app/.env.mediapipe ztna:latest
```

**Run in Kubernetes:**
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: ztna-config
data:
  .env.mediapipe: |
    MEDIAPIPE_SIMILARITY_THRESHOLD=0.37
    MEDIAPIPE_EYE_AR_THRESHOLD=0.20
    # ... other settings
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ztna
spec:
  template:
    spec:
      containers:
      - name: ztna
        image: ztna:latest
        volumeMounts:
        - name: config
          mountPath: /app/.env.mediapipe
          subPath: .env.mediapipe
      volumes:
      - name: config
        configMap:
          name: ztna-config
```

---

### Scenario 4: Terraform/Infrastructure as Code

**File: `terraform/ztna.tf`**

```hcl
# AWS Lambda
resource "aws_lambda_function" "ztna" {
  filename      = "ztna.zip"
  function_name = "ztna-face-recognition"
  role          = aws_iam_role.ztna.arn
  handler       = "face_worker.lambda_handler"
  runtime       = "python3.11"
  
  environment {
    variables = {
      MEDIAPIPE_SIMILARITY_THRESHOLD = var.similarity_threshold
      MEDIAPIPE_EYE_AR_THRESHOLD     = var.eye_ar_threshold
      MEDIAPIPE_MIN_FACE_SIZE        = var.min_face_size
    }
  }
}

# AWS Secrets Manager
resource "aws_secretsmanager_secret" "mediapipe_config" {
  name = "ztna/mediapipe/config"
}

resource "aws_secretsmanager_secret_version" "mediapipe_config" {
  secret_id = aws_secretsmanager_secret.mediapipe_config.id
  secret_string = jsonencode({
    MEDIAPIPE_SIMILARITY_THRESHOLD = var.similarity_threshold
    MEDIAPIPE_EYE_AR_THRESHOLD     = var.eye_ar_threshold
  })
}
```

---

## Configuration Management

### Option 1: Environment Variables (Recommended for Cloud)

```bash
# Export before running
export MEDIAPIPE_SIMILARITY_THRESHOLD=0.37
export MEDIAPIPE_EYE_AR_THRESHOLD=0.20
export MEDIAPIPE_MIN_FACE_SIZE=100

python ztna.py
```

**Advantages:**
- ✅ Cloud-native (12-factor app)
- ✅ Works in Docker/K8s
- ✅ Easy in CI/CD
- ✅ No files to manage

---

### Option 2: .env File (Recommended for Local Development)

```bash
# Create from template
cp .env.mediapipe.example .env.mediapipe

# Edit
nano .env.mediapipe

# Run (loads automatically)
python ztna.py
```

**Advantages:**
- ✅ All settings in one file
- ✅ Version-controlable (but excluded)
- ✅ Easy to understand
- ✅ Clear inheritance (env vars override .env)

---

### Option 3: Secrets Manager (Recommended for Production)

**AWS Secrets Manager:**
```python
import boto3
import json

client = boto3.client('secretsmanager')
response = client.get_secret_value(SecretId='ztna/mediapipe/prod')
secrets = json.loads(response['SecretString'])

os.environ.update(secrets)
```

**Azure Key Vault:**
```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

credential = DefaultAzureCredential()
client = SecretClient(vault_url='https://ztna.vault.azure.net/', credential=credential)

config = {
    'MEDIAPIPE_SIMILARITY_THRESHOLD': client.get_secret('similarity-threshold').value,
    'MEDIAPIPE_EYE_AR_THRESHOLD': client.get_secret('eye-ar-threshold').value,
}
os.environ.update(config)
```

**Advantages:**
- ✅ Secure credential storage
- ✅ Audit trails
- ✅ Automatic rotation
- ✅ Access control

---

## Environment-Specific Configurations

### Development (Loose)

**.env.mediapipe.dev:**
```env
MEDIAPIPE_SIMILARITY_THRESHOLD=0.33
MEDIAPIPE_EYE_AR_THRESHOLD=0.23
MEDIAPIPE_MIN_FACE_SIZE=80
MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE=3
MEDIAPIPE_VERIFICATION_MATCH_FRAMES=1
MEDIAPIPE_ENROLLMENT_STAGE_TIMEOUT=30
MEDIAPIPE_DEBUG_LOGGING=1
MEDIAPIPE_ALLOW_FALLBACK=1
```

**Use:**
```bash
cp .env.mediapipe.dev .env.mediapipe
python ztna.py  # Lenient, good for testing
```

---

### Staging (Balanced)

**.env.mediapipe.staging:**
```env
MEDIAPIPE_SIMILARITY_THRESHOLD=0.363
MEDIAPIPE_EYE_AR_THRESHOLD=0.21
MEDIAPIPE_MIN_FACE_SIZE=100
MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE=5
MEDIAPIPE_VERIFICATION_MATCH_FRAMES=3
MEDIAPIPE_ENROLLMENT_STAGE_TIMEOUT=20
MEDIAPIPE_DEBUG_LOGGING=0
MEDIAPIPE_ALLOW_FALLBACK=1
```

**Use:**
```bash
cp .env.mediapipe.staging .env.mediapipe
python ztna.py  # Balanced security and usability
```

---

### Production (Strict)

**.env.mediapipe.production:**
```env
MEDIAPIPE_SIMILARITY_THRESHOLD=0.37
MEDIAPIPE_EYE_AR_THRESHOLD=0.20
MEDIAPIPE_MIN_FACE_SIZE=120
MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE=8
MEDIAPIPE_VERIFICATION_MATCH_FRAMES=5
MEDIAPIPE_ENROLLMENT_STAGE_TIMEOUT=15
MEDIAPIPE_DEBUG_LOGGING=0
MEDIAPIPE_ALLOW_FALLBACK=0
MEDIAPIPE_STRICT_ENROLLMENT=1
MEDIAPIPE_STRICT_VERIFICATION=1
```

**Use:**
```bash
# In production deployment pipeline
aws s3 cp s3://secrets-bucket/.env.mediapipe.production .env.mediapipe
python ztna.py  # Tight security
```

---

## Monitoring & Troubleshooting

### Enable Debug Logging

**Temporarily:**
```bash
export MEDIAPIPE_DEBUG_LOGGING=1
python ztna.py
```

**Permanently:**
```env
# In .env.mediapipe
MEDIAPIPE_DEBUG_LOGGING=1
```

### Check Configuration is Loaded

```bash
python -c "
import os
from dotenv import load_dotenv

load_dotenv('.env.mediapipe')

print('Loaded Configuration:')
print('  SIMILARITY_THRESHOLD:', os.getenv('MEDIAPIPE_SIMILARITY_THRESHOLD'))
print('  EYE_AR_THRESHOLD:', os.getenv('MEDIAPIPE_EYE_AR_THRESHOLD'))
print('  MIN_FACE_SIZE:', os.getenv('MEDIAPIPE_MIN_FACE_SIZE'))
"
```

### Monitor Production

```bash
# Check logs
tail -f production_data/audit.log

# Monitor rejection rates
grep "similarity" production_data/audit.log | grep -i "fail" | wc -l

# Check performance
grep "timestamp" production_data/audit.log | tail -100 | python -c "
import sys, json, statistics
times = []
for line in sys.stdin:
    try:
        times.append(float(line.split(':')[1]))
    except: pass
if times:
    print(f'Avg: {statistics.mean(times):.2f}s')
    print(f'P50: {statistics.median(times):.2f}s')
"
```

---

## Troubleshooting Deployment

### Configuration Not Loading

```bash
# 1. Check file exists
ls -la .env.mediapipe

# 2. Check python-dotenv
pip list | grep dotenv

# 3. Check syntax
cat .env.mediapipe | head -10

# 4. Test manually
python -c "
from dotenv import load_dotenv
import os
load_dotenv('.env.mediapipe')
print(os.getenv('MEDIAPIPE_SIMILARITY_THRESHOLD'))
"
```

### Models Not Found

```bash
# 1. Check if downloaded
ls -lah models/

# 2. Download manually
python download_face_landmarker.py

# 3. Check paths in config
grep MODEL .env.mediapipe

# 4. Verify model files
file models/*.onnx
file models/*.task
```

### Performance Issues

```bash
# 1. Check if debug logging is ON (slow)
grep DEBUG_LOGGING .env.mediapipe
# Should be: MEDIAPIPE_DEBUG_LOGGING=0

# 2. Adjust thresholds to reduce computation
# Higher MEDIAPIPE_MIN_FACE_SIZE = faster detection
# Lower MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE = faster enrollment
```

---

## Checklist Before Production

- [ ] All code committed to git (no .env.mediapipe)
- [ ] Configuration file created (.env.mediapipe)
- [ ] Configuration validated with `setup_mediapipe_tasks.py`
- [ ] Models downloaded and verified
- [ ] Debug logging disabled: `MEDIAPIPE_DEBUG_LOGGING=0`
- [ ] Thresholds tuned for your users
- [ ] Load testing passed
- [ ] Security review completed
- [ ] Backup/disaster recovery plan in place
- [ ] Monitoring setup (logs, metrics, alerts)
- [ ] Support documentation prepared
- [ ] Team trained on configuration tuning

---

## Support

| Issue | Solution |
|---|---|
| **Configuration not loading** | Check .env.mediapipe exists, python-dotenv installed |
| **Models not downloading** | Check internet, storage space, manual download |
| **Users rejected** | Lower SIMILARITY_THRESHOLD, enable debug logging |
| **Blink not detected** | Lower EYE_AR_THRESHOLD, check lighting |
| **Performance slow** | Disable debug logging, increase MIN_FACE_SIZE |
| **High false rejection** | Lower similarity threshold, adjust timeouts |
| **High false acceptance** | Raise similarity threshold, more frames required |

---

## Summary

✅ **Code ready for git**
✅ **Configuration externalized**
✅ **Multiple deployment options**
✅ **Environment-specific configs**
✅ **Production-ready**

**Next Step**: Follow your chosen deployment scenario above.
