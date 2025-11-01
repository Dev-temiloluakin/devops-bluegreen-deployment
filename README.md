# 🚀 Blue/Green Deployment with Auto-Failover & Observability

A production-ready Blue/Green deployment system using Nginx, Docker, and real-time monitoring with Slack alerts.

## 📋 Table of Contents
- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Testing](#testing)
- [Monitoring](#monitoring)
- [Troubleshooting](#troubleshooting)

---

## ✨ Features

### Stage 2: Blue/Green Deployment
- ✅ Automatic failover between Blue and Green app instances
- ✅ Zero-downtime switching with Nginx upstream health checks
- ✅ Manual pool toggle via environment variables
- ✅ Request retry logic for transparent error handling
- ✅ Header forwarding (X-App-Pool, X-Release-Id)

### Stage 3: Observability & Alerts
- ✅ Real-time log monitoring with Python watcher
- ✅ Slack alerts for failover events
- ✅ High error rate detection with sliding window analysis
- ✅ Configurable thresholds and alert cooldowns
- ✅ Detailed Nginx logging with pool and upstream information

---

## 🏗️ Architecture

```
                                    ┌─────────────────┐
                                    │   Slack API     │
                                    └────────▲────────┘
                                             │
                                             │ Alerts
                                             │
                    ┌────────────────────────┴────────┐
                    │                                  │
    Client          │   Docker Compose Network         │
      │             │                                  │
      │             │  ┌─────────────────────────┐    │
      │             │  │  Alert Watcher (Python) │────┘
      │             │  │  - Tails Nginx logs     │
      ▼             │  │  - Detects failovers    │
┌──────────┐        │  │  - Calculates error %   │
│  :8080   │        │  └─────────────────────────┘
│  Nginx   │◄───────┤           │ reads
│  Proxy   │        │           │
└────┬─────┘        │  ┌────────▼──────────┐
     │              │  │   Nginx Logs       │
     │              │  │  (Shared Volume)   │
     │              │  └────────────────────┘
     │              │
     │  Primary     │  ┌─────────────────┐
     ├─────────────►│  │   App Blue      │◄─── :8081 (chaos port)
     │              │  │  (v1.0.0-blue)  │
     │              │  └─────────────────┘
     │              │
     │  Backup      │  ┌─────────────────┐
     └─────────────►│  │   App Green     │◄─── :8082 (chaos port)
        (on fail)   │  │ (v1.0.0-green)  │
                    │  └─────────────────┘
                    │                                  │
                    └──────────────────────────────────┘
```

**Traffic Flow:**
1. Client requests go to Nginx (:8080)
2. Nginx routes to primary pool (Blue by default)
3. If primary fails, Nginx automatically retries to backup (Green)
4. All requests are logged with pool and status information
5. Alert Watcher monitors logs and sends Slack notifications

---

## 🔧 Prerequisites

- **WSL 2** with Ubuntu 20.04+ (or any Linux distribution)
- **Docker** 20.10+ ([Install Guide](https://docs.docker.com/desktop/windows/wsl/))
- **Docker Compose** v2.0+
- **curl** (for testing)
- **Slack Workspace** with webhook access

---

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Create project directory
mkdir devops-bluegreen-project
cd devops-bluegreen-project

# Create directory structure
mkdir -p watcher

# Copy all configuration files to their locations
# (Use the artifacts provided above)
```

### 2. Get Slack Webhook URL

1. Go to https://api.slack.com/messaging/webhooks
2. Click "Create New App" → "From Scratch"
3. Name your app (e.g., "DevOps Alerts") and select your workspace
4. Navigate to "Incoming Webhooks" and activate them
5. Click "Add New Webhook to Workspace"
6. Select a channel (e.g., #devops-alerts)
7. Copy the webhook URL (looks like: `https://hooks.slack.com/services/T00.../B00.../XXX...`)

### 3. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your values
nano .env
```

**Required Configuration:**
```bash
# Application images (replace with actual image URLs)
BLUE_IMAGE=your-docker-registry/app:blue
GREEN_IMAGE=your-docker-registry/app:green

# Initial active pool
ACTIVE_POOL=blue

# Release identifiers
RELEASE_ID_BLUE=v1.0.0-blue
RELEASE_ID_GREEN=v1.0.0-green

# Operator name (appears in all Slack alerts)
OPERATOR_NAME=Akinbile Terdo

# Slack webhook (REQUIRED for Stage 3)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL

# Alert thresholds
ERROR_RATE_THRESHOLD=2        # Alert if >2% errors
WINDOW_SIZE=200               # Check last 200 requests
ALERT_COOLDOWN_SEC=300        # 5 minutes between similar alerts
```

### 4. Start the System

```bash
# Start all services
docker compose up -d

# Verify all containers are running
docker compose ps

# Expected output:
# NAME            STATUS          PORTS
# nginx_proxy     Up             0.0.0.0:8080->80/tcp
# app_blue        Up (healthy)   0.0.0.0:8081->3000/tcp
# app_green       Up (healthy)   0.0.0.0:8082->3000/tcp
# alert_watcher   Up
```

### 5. Verify Deployment

```bash
# Test the main endpoint
curl -i http://localhost:8080/version

# You should see:
# HTTP/1.1 200 OK
# X-App-Pool: blue
# X-Release-Id: v1.0.0-blue
# {"version":"1.0.0","pool":"blue"}
```

---

## 🧪 Testing

### Test 1: Baseline Functionality

```bash
# Send 20 requests and verify all are successful
for i in {1..20}; do
  response=$(curl -s -w "\n%{http_code}" http://localhost:8080/version)
  echo "Request $i: $response" | grep -E "200|blue"
done
```

**Expected:** All requests return 200 and show `blue` pool.

---

### Test 2: Chaos Failover Test

This simulates a production outage and verifies automatic failover.

```bash
# Step 1: Induce chaos on Blue (simulate crash)
echo "🔥 Inducing chaos on Blue..."
curl -X POST "http://localhost:8081/chaos/start?mode=error"

# Step 2: Generate traffic to trigger failover
echo "📊 Generating traffic..."
for i in {1..50}; do
  response=$(curl -s http://localhost:8080/version)
  pool=$(echo $response | grep -o '"pool":"[^"]*"' | cut -d'"' -f4)
  echo "Request $i - Pool: $pool"
  sleep 0.2
done

# Step 3: Check Slack for failover alert
echo "📱 Check your Slack channel for: 'Failover Detected: BLUE → GREEN'"

# Step 4: Stop chaos to allow recovery
sleep 5
curl -X POST "http://localhost:8081/chaos/stop"
echo "✅ Chaos stopped - Blue should recover"
```

**Expected Results:**
- First few requests may show `blue`
- After chaos, requests switch to `green`
- Zero 500 errors received by client (Nginx handles retry)
- Slack alert: "Failover Detected" within 1 minute

---

### Test 3: Error Rate Alert Test

This simulates intermittent errors to trigger error rate monitoring.

```bash
# Create a script to generate mixed traffic
cat > test_error_rate.sh << 'EOF'
#!/bin/bash
# Trigger intermittent errors to exceed threshold

echo "🔥 Starting error rate test..."

# Induce chaos with intermittent errors
curl -X POST "http://localhost:8081/chaos/start?mode=error&rate=10"

# Generate 250 requests (> WINDOW_SIZE)
for i in {1..250}; do
  status=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/version)
  echo "Request $i: $status"
  sleep 0.1
done

# Stop chaos
curl -X POST "http://localhost:8081/chaos/stop"

echo "✅ Test complete - Check Slack for error rate alert"
EOF

chmod +x test_error_rate.sh
./test_error_rate.sh
```

**Expected Results:**
- Error rate exceeds 2% threshold
- Slack alert: "High Error Rate Detected" appears
- Alert includes current error percentage and timestamp

---

### Test 4: Manual Pool Toggle

```bash
# Step 1: Verify current pool
curl -I http://localhost:8080/version | grep X-App-Pool
# Output: X-App-Pool: blue

# Step 2: Edit .env to switch pools
sed -i 's/ACTIVE_POOL=blue/ACTIVE_POOL=green/' .env

# Step 3: Reload Nginx configuration
docker exec nginx_proxy nginx -s reload

# Step 4: Verify switch
curl -I http://localhost:8080/version | grep X-App-Pool
# Output: X-App-Pool: green

# Step 5: Check Slack for failover alert
```

**Expected:** Traffic switches to green, alert sent to Slack.

---

## 📊 Monitoring

### View Real-Time Logs

```bash
# Watch all services
docker compose logs -f

# Watch only alert watcher
docker logs -f alert_watcher

# Watch Nginx access logs
docker exec nginx_proxy tail -f /var/log/nginx/access.log

# Watch Nginx error logs
docker exec nginx_proxy tail -f /var/log/nginx/error.log
```

### Check Current Status

```bash
# Quick status check script
cat > status.sh << 'EOF'
#!/bin/bash
echo "=== System Status ==="
echo ""
echo "Active Pool:"
curl -s http://localhost:8080/version | grep -o '"pool":"[^"]*"'
echo ""
echo "Release:"
curl -s http://localhost:8080/version | grep -o '"version":"[^"]*"'
echo ""
echo "Container Health:"
docker ps --format "table {{.Names}}\t{{.Status}}"
echo ""
echo "Recent Errors (last 20 requests):"
docker exec nginx_proxy tail -n 20 /var/log/nginx/access.log | grep "upstream_status=5" | wc -l
EOF

chmod +x status.sh
./status.sh
```

### Slack Alert Examples

**1. Failover Alert:**
```
🚨 Failover Event
🔄 Failover Detected
Previous Pool: BLUE
Current Pool: GREEN
Timestamp: 2025-11-01 14:30:00

Action Required: Check health of BLUE pool
```

**2. Error Rate Alert:**
```
🚨 High Error Rate
⚠️ High Error Rate Detected
Current Error Rate: 5.2%
Threshold: 2%
Window Size: 200 requests
Timestamp: 2025-11-01 14:35:00

Action Required: Investigate upstream service health
```

---

## 🐛 Troubleshooting

### Issue: No Slack Alerts Appearing

**Diagnosis:**
```bash
# Check if watcher is running
docker logs alert_watcher

# Verify webhook URL is set
docker exec alert_watcher env | grep SLACK_WEBHOOK_URL
```

**Solutions:**
1. Verify webhook URL in `.env` is correct
2. Test webhook manually:
   ```bash
   curl -X POST -H 'Content-type: application/json' \
     --data '{"text":"Test alert"}' \
     YOUR_WEBHOOK_URL
   ```
3. Check watcher logs for errors

---

### Issue: Failover Not Occurring

**Diagnosis:**
```bash
# Check if Blue is truly failing
curl http://localhost:8081/version

# Check Nginx upstream status
docker exec nginx_proxy cat /var/log/nginx/error.log | tail -20
```

**Solutions:**
1. Verify chaos mode is active:
   ```bash
   curl http://localhost:8081/chaos/status
   ```
2. Check Nginx timeout settings (should be 3-5s)
3. Ensure `max_fails=2` and `fail_timeout=10s` in nginx.conf

---

### Issue: Both Pools Showing Errors

**Diagnosis:**
```bash
# Test both pools directly
curl http://localhost:8081/healthz
curl http://localhost:8082/healthz

# Check Docker resources
docker stats --no-stream
```

**Solutions:**
1. Restart all services:
   ```bash
   docker compose down
   docker compose up -d
   ```
2. Check system resources (CPU, memory)
3. Review application logs for systematic issues

---

### Issue: Logs Not Being Written

**Diagnosis:**
```bash
# Check if log file exists
docker exec nginx_proxy ls -la /var/log/nginx/

# Check watcher's log file path
docker exec alert_watcher env | grep LOG_FILE
```

**Solutions:**
1. Verify shared volume is mounted:
   ```bash
   docker volume inspect devops-bluegreen-project_nginx_logs
   ```
2. Restart Nginx:
   ```bash
   docker restart nginx_proxy
   ```

---

## 📁 Project Structure

```
devops-bluegreen-project/
├── docker-compose.yml          # Orchestration configuration
├── nginx.conf.template         # Nginx upstream & failover config
├── .env                        # Environment variables (not in git)
├── .env.example                # Example configuration
├── README.md                   # This file
├── runbook.md                  # Operational procedures
├── watcher/
│   ├── Dockerfile              # Alert watcher container
│   ├── watcher.py              # Log monitoring script
│   └── requirements.txt        # Python dependencies
└── screenshots/                # Verification screenshots
    ├── 01-slack-failover.png
    ├── 02-slack-error-rate.png
    └── 03-nginx-logs.png
```

---

## 🔒 Security Notes

- **Never commit `.env` to version control** (contains Slack webhook)
- Use `.env.example` for sharing configuration templates
- Restrict Slack webhook permissions to specific channels
- Consider using Docker secrets in production
- Implement rate limiting on Nginx for production use

---

## 📚 Additional Resources

- **Runbook:** See `runbook.md` for operational procedures
- **Nginx Docs:** http://nginx.org/en/docs/http/ngx_http_upstream_module.html
- **Docker Compose:** https://docs.docker.com/compose/
- **Slack Webhooks:** https://api.slack.com/messaging/webhooks

---

## 🤝 Contributing

This is a learning project for DevOps internship. Suggestions for improvement:
1. Add Prometheus metrics export
2. Implement graceful shutdown
3. Add database connection pooling
4. Create Terraform/IaC deployment

---

## 📝 License

Educational project for DevOps internship training.

---

## 🎓 Learning Outcomes

After completing this project, you will understand:
- ✅ Blue/Green deployment patterns
- ✅ Nginx upstream configuration and health checks
- ✅ Docker Compose orchestration
- ✅ Real-time log analysis with Python
- ✅ Incident response and runbook creation
- ✅ Production observability patterns
