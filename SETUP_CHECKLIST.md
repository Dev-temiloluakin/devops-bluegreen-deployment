# ✅ Setup Checklist - Akinbile Terdo

Use this checklist to ensure everything is configured correctly before testing.

---

## 📋 Pre-Deployment Checklist

### 1. Files Created
- [ ] `docker-compose.yml` in project root
- [ ] `nginx.conf.template` in project root
- [ ] `.env` file (copied from `.env.example`)
- [ ] `watcher/` directory created
- [ ] `watcher/watcher.py` script
- [ ] `watcher/requirements.txt`
- [ ] `watcher/Dockerfile`
- [ ] `runbook.md` documentation
- [ ] `README.md` documentation
- [ ] `screenshots/` directory for verification images

### 2. Environment Variables Configured

Open your `.env` file and verify:

```bash
# ✅ Check each variable is set (no empty values)
cat .env
```

Required values:
- [ ] `BLUE_IMAGE=` (your actual image URL)
- [ ] `GREEN_IMAGE=` (your actual image URL)
- [ ] `ACTIVE_POOL=blue`
- [ ] `RELEASE_ID_BLUE=v1.0.0-blue` (or your version)
- [ ] `RELEASE_ID_GREEN=v1.0.0-green` (or your version)
- [ ] `PORT=3000`
- [ ] `OPERATOR_NAME=Akinbile Terdo` ⭐
- [ ] `SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...` ⭐
- [ ] `ERROR_RATE_THRESHOLD=2`
- [ ] `WINDOW_SIZE=200`
- [ ] `ALERT_COOLDOWN_SEC=300`

### 3. Slack Workspace Setup
- [ ] Created Slack app at https://api.slack.com/apps
- [ ] Enabled "Incoming Webhooks"
- [ ] Created webhook for a channel (e.g., #devops-alerts)
- [ ] Copied webhook URL to `.env` file
- [ ] Tested webhook with curl:
  ```bash
  curl -X POST -H 'Content-type: application/json' \
    --data '{"text":"Test from Akinbile Terdo"}' \
    YOUR_WEBHOOK_URL
  ```
- [ ] Received test message in Slack channel

### 4. Docker Environment
- [ ] Docker Desktop running (check system tray)
- [ ] WSL integration enabled for Docker
- [ ] Can run: `docker --version`
- [ ] Can run: `docker compose --version`
- [ ] Enough disk space: `docker system df`

---

## 🚀 Deployment Checklist

### 1. Build and Start Services

```bash
# Navigate to project directory
cd ~/devops-bluegreen-project

# Start all services
docker compose up -d

# Verify all containers are running
docker compose ps
```

Expected output:
- [ ] `nginx_proxy` - Status: Up
- [ ] `app_blue` - Status: Up (healthy)
- [ ] `app_green` - Status: Up (healthy)
- [ ] `alert_watcher` - Status: Up

### 2. Check Container Logs

```bash
# Check for any errors
docker compose logs --tail=50

# Check watcher specifically
docker logs alert_watcher
```

You should see:
- [ ] `🚀 Log Watcher Started`
- [ ] `Operator: Akinbile Terdo` ⭐
- [ ] `✅ Log file found`
- [ ] No Python errors

### 3. Test Basic Connectivity

```bash
# Test Nginx
curl http://localhost:8080/nginx-health
# Expected: "Nginx OK"

# Test main endpoint
curl -i http://localhost:8080/version
```

Verify response headers:
- [ ] `HTTP/1.1 200 OK`
- [ ] `X-App-Pool: blue`
- [ ] `X-Release-Id: v1.0.0-blue` (or your version)
- [ ] Response body contains JSON with pool info

### 4. Test Direct Container Access

```bash
# Test Blue directly
curl http://localhost:8081/version

# Test Green directly
curl http://localhost:8082/version
```

- [ ] Both return 200 OK
- [ ] Blue shows `"pool":"blue"`
- [ ] Green shows `"pool":"green"`

---

## 🧪 Testing Checklist

### Test 1: Baseline Traffic
```bash
for i in {1..20}; do
  curl -s http://localhost:8080/version | grep -o '"pool":"[^"]*"'
done
```

- [ ] All 20 requests show `"pool":"blue"`
- [ ] No errors or timeouts

### Test 2: Chaos Failover Test
```bash
# Step 1: Start chaos
curl -X POST "http://localhost:8081/chaos/start?mode=error"

# Step 2: Generate traffic
for i in {1..50}; do
  curl -s http://localhost:8080/version | grep -o '"pool":"[^"]*"'
  sleep 0.2
done

# Step 3: Stop chaos
curl -X POST "http://localhost:8081/chaos/stop"
```

Expected results:
- [ ] First requests show `"pool":"blue"`
- [ ] Later requests switch to `"pool":"green"`
- [ ] **Slack alert received**: "Failover Detected"
- [ ] Alert shows "Detected by: Akinbile Terdo" ⭐
- [ ] Alert footer shows "Operator: Akinbile Terdo" ⭐

### Test 3: Error Rate Alert Test
```bash
# Generate mixed traffic with errors
curl -X POST "http://localhost:8081/chaos/start?mode=error&rate=10"

for i in {1..250}; do
  curl -s -o /dev/null http://localhost:8080/version
  sleep 0.05
done

curl -X POST "http://localhost:8081/chaos/stop"
```

- [ ] **Slack alert received**: "High Error Rate Detected"
- [ ] Alert shows "Detected by: Akinbile Terdo" ⭐
- [ ] Alert shows error percentage > 2%

### Test 4: Manual Pool Toggle
```bash
# Edit .env
sed -i 's/ACTIVE_POOL=blue/ACTIVE_POOL=green/' .env

# Reload Nginx
docker exec nginx_proxy nginx -s reload

# Verify
curl -I http://localhost:8080/version | grep X-App-Pool
```

- [ ] Pool switched to green
- [ ] **Slack alert received**: "Failover Event"
- [ ] Alert shows "Detected by: Akinbile Terdo" ⭐

---

## 📸 Screenshot Checklist

Before submitting, capture these screenshots:

### Screenshot 1: Failover Alert in Slack
- [ ] Shows "🚨 Failover Event" title
- [ ] Shows "Previous Pool: BLUE"
- [ ] Shows "Current Pool: GREEN"
- [ ] Shows "**Detected by: Akinbile Terdo**" ⭐
- [ ] Shows footer: "DevOps Monitoring | Operator: Akinbile Terdo" ⭐
- [ ] Shows timestamp
- [ ] Channel name visible (#devops-alerts)
- [ ] Screenshot is clear and readable

### Screenshot 2: Error Rate Alert in Slack
- [ ] Shows "🚨 High Error Rate" title
- [ ] Shows "Current Error Rate: X.XX%"
- [ ] Shows "**Detected by: Akinbile Terdo**" ⭐
- [ ] Shows footer: "DevOps Monitoring | Operator: Akinbile Terdo" ⭐
- [ ] Shows timestamp
- [ ] Screenshot is clear and readable

### Screenshot 3: Nginx Logs
```bash
# Get structured logs
docker exec nginx_proxy tail -20 /var/log/nginx/access.log
```

Screenshot should show:
- [ ] Lines with `pool=blue` or `pool=green`
- [ ] Lines with `upstream_status=200` or `upstream_status=5xx`
- [ ] Lines with `upstream=` showing container IPs
- [ ] Lines with `request_time=` and `upstream_response_time=`
- [ ] At least 10-15 log lines visible
- [ ] Screenshot is clear and readable

---

## 🎯 Final Verification

Before submitting:

### GitHub Repository
- [ ] All files committed and pushed
- [ ] Repository is public
- [ ] README.md has clear setup instructions
- [ ] `.env.example` present (`.env` NOT committed!)
- [ ] All screenshots added to `screenshots/` directory
- [ ] Repository URL ready for submission form

### Documentation
- [ ] README.md explains setup process
- [ ] runbook.md has operator procedures
- [ ] Comments in code explain what it does
- [ ] Your name appears in alert configurations

### Submission Form
- [ ] GitHub repository URL
- [ ] Screenshot 1 uploaded (Failover alert)
- [ ] Screenshot 2 uploaded (Error rate alert)
- [ ] Screenshot 3 uploaded (Nginx logs)
- [ ] Your name: **Akinbile Terdo**
- [ ] Confirmation that all tests passed

---

## 🐛 Troubleshooting Quick Fixes

### If containers won't start:
```bash
docker compose down
docker system prune -f
docker compose up -d
```

### If Slack webhook doesn't work:
```bash
# Test directly
curl -X POST -H 'Content-type: application/json' \
  --data '{"text":"Test"}' YOUR_WEBHOOK_URL

# Check watcher logs
docker logs alert_watcher | grep -i slack
```

### If no failover happens:
```bash
# Check chaos is active
curl http://localhost:8081/chaos/status

# Check Nginx error logs
docker exec nginx_proxy cat /var/log/nginx/error.log | tail -20
```

### If logs aren't being written:
```bash
# Check volume
docker volume inspect devops-bluegreen-project_nginx_logs

# Restart Nginx
docker restart nginx_proxy
```

---

## ✅ Success Criteria

Your project is ready for submission when:

1. ✅ All containers run without errors
2. ✅ Baseline traffic works (all blue)
3. ✅ Chaos failover switches to green automatically
4. ✅ Slack receives alerts with **your name** (Akinbile Terdo)
5. ✅ Screenshots clearly show your name in alerts
6. ✅ GitHub repository is complete and public
7. ✅ Documentation is clear and professional

---

## 🎉 Ready to Submit!

When all checkboxes are ticked, you're ready to:
1. Take final screenshots
2. Add screenshots to `screenshots/` directory
3. Commit and push to GitHub
4. Submit via Google Form: https://forms.gle/6tjAzj1zprsiPcgX6

