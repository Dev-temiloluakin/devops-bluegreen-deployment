# 📖 Operations Runbook - Blue/Green Deployment

## Overview
This runbook provides step-by-step procedures for responding to alerts from the Blue/Green deployment monitoring system.

---

## 🚨 Alert Types & Response Procedures

### 1. Failover Event Alert

**Alert Message:**
```
🔄 Failover Detected
Previous Pool: BLUE
Current Pool: GREEN
Timestamp: 2025-11-01 14:30:00
Action Required: Check health of BLUE pool
```

**What This Means:**
- Traffic has automatically switched from the primary pool to the backup pool
- This happens when the primary pool fails health checks or returns 5xx errors
- Nginx detected the failure and routed traffic to maintain service availability

**Immediate Actions:**
1. **Verify Current Status**
   ```bash
   # Check which pool is serving traffic
   curl http://localhost:8080/version
   # Look for X-App-Pool header
   ```

2. **Check Failed Pool Health**
   ```bash
   # If Blue failed, check Blue directly
   curl http://localhost:8081/healthz
   curl http://localhost:8081/version
   
   # Check container logs
   docker logs app_blue
   ```

3. **Review Nginx Logs**
   ```bash
   docker exec nginx_proxy tail -n 100 /var/log/nginx/error.log
   ```

4. **Investigate Root Cause**
   - Check application logs for errors
   - Verify resource usage (CPU, memory)
   - Check for recent deployments or changes

**Recovery Steps:**
1. **Stop Chaos Mode** (if testing)
   ```bash
   curl -X POST http://localhost:8081/chaos/stop
   ```

2. **Verify Pool Recovery**
   ```bash
   # Wait 30-60 seconds for health checks to pass
   # Then verify pool is healthy
   curl http://localhost:8081/healthz
   ```

3. **Monitor Automatic Recovery**
   - Nginx will automatically route traffic back when the pool becomes healthy
   - Watch for recovery confirmation in logs

**When to Escalate:**
- If the failed pool doesn't recover within 5 minutes
- If both pools are showing errors
- If failover occurs more than 3 times in 1 hour

---

### 2. High Error Rate Alert

**Alert Message:**
```
⚠️ High Error Rate Detected
Current Error Rate: 5.2%
Threshold: 2%
Window Size: 200 requests
Timestamp: 2025-11-01 14:35:00
Action Required: Investigate upstream service health
```

**What This Means:**
- More than the threshold percentage of requests are returning 5xx errors
- This may indicate degraded service quality
- Could be caused by application bugs, resource exhaustion, or external dependencies

**Immediate Actions:**
1. **Verify Current Error Rate**
   ```bash
   # Check recent requests
   docker exec nginx_proxy tail -n 200 /var/log/nginx/access.log | grep "upstream_status=5"
   ```

2. **Check Both Pools**
   ```bash
   # Test Blue
   for i in {1..10}; do
     curl -s -o /dev/null -w "Blue: %{http_code}\n" http://localhost:8081/version
     sleep 0.5
   done
   
   # Test Green
   for i in {1..10}; do
     curl -s -o /dev/null -w "Green: %{http_code}\n" http://localhost:8082/version
     sleep 0.5
   done
   ```

3. **Review Application Logs**
   ```bash
   docker logs --tail=200 app_blue
   docker logs --tail=200 app_green
   ```

4. **Check Resource Usage**
   ```bash
   docker stats --no-stream
   ```

**Recovery Steps:**
1. **If One Pool Has High Errors:**
   - Consider manually toggling to the healthy pool
   ```bash
   # Edit .env file
   ACTIVE_POOL=green  # or blue
   
   # Reload Nginx
   docker exec nginx_proxy nginx -s reload
   ```

2. **If Both Pools Have Errors:**
   - This indicates a systematic issue
   - Check database connections, external APIs, etc.
   - Consider rolling back recent changes

3. **Clear Error State** (if resolved)
   - Monitor for 5-10 minutes to confirm error rate drops
   - Verify the alert cooldown period has passed

**When to Escalate:**
- If error rate exceeds 10%
- If errors persist for more than 10 minutes
- If the root cause is unclear

---

### 3. Recovery Confirmation

**Alert Message:**
```
✅ System Recovered
Previous Pool: GREEN (backup)
Current Pool: BLUE (primary)
Timestamp: 2025-11-01 14:45:00
```

**What This Means:**
- The primary pool has recovered and is now serving traffic again
- System has returned to normal operating state

**Actions:**
1. **Verify Stability**
   - Monitor for 30 minutes to ensure no recurring issues
   - Check error rates remain below threshold

2. **Document Incident**
   - Record what caused the failover
   - Note duration of outage
   - Document any manual interventions

---

## 🛠️ Manual Operations

### Toggle Active Pool
To manually switch between Blue and Green:

```bash
# 1. Edit .env file
nano .env
# Change: ACTIVE_POOL=blue  →  ACTIVE_POOL=green

# 2. Reload Nginx configuration
docker exec nginx_proxy nginx -s reload

# 3. Verify the switch
curl -I http://localhost:8080/version | grep X-App-Pool
```

### Planned Maintenance Mode
To suppress alerts during planned maintenance:

1. **Before Maintenance:**
   ```bash
   # Stop the alert watcher temporarily
   docker stop alert_watcher
   ```

2. **Perform Maintenance:**
   - Deploy new versions
   - Toggle pools as needed
   - Run tests

3. **After Maintenance:**
   ```bash
   # Restart alert watcher
   docker start alert_watcher
   ```

### Testing Alerts
To test the alerting system:

```bash
# 1. Induce chaos on active pool
curl -X POST http://localhost:8081/chaos/start?mode=error

# 2. Generate traffic to trigger failover
for i in {1..50}; do
  curl http://localhost:8080/version
  sleep 0.1
done

# 3. Check Slack for failover alert

# 4. Stop chaos to allow recovery
curl -X POST http://localhost:8081/chaos/stop
```

---

## 📊 Monitoring Commands

### Check Current Status
```bash
# Which pool is active?
curl -I http://localhost:8080/version | grep X-App-Pool

# What release is deployed?
curl -I http://localhost:8080/version | grep X-Release-Id

# Are containers healthy?
docker ps --format "table {{.Names}}\t{{.Status}}"
```

### View Logs
```bash
# Nginx access logs (with pool info)
docker exec nginx_proxy tail -f /var/log/nginx/access.log

# Nginx error logs
docker exec nginx_proxy tail -f /var/log/nginx/error.log

# Application logs
docker logs -f app_blue
docker logs -f app_green

# Alert watcher logs
docker logs -f alert_watcher
```

### Health Checks
```bash
# Check all endpoints
curl http://localhost:8080/nginx-health     # Nginx health
curl http://localhost:8081/healthz          # Blue health
curl http://localhost:8082/healthz          # Green health
curl http://localhost:8080/version          # Active pool version
```

---

## 🚑 Emergency Procedures

### Complete System Failure
If all pools are down:

```bash
# 1. Check Docker resources
docker system df
docker system prune -f  # If low on resources

# 2. Restart all services
docker compose down
docker compose up -d

# 3. Monitor startup
docker compose logs -f
```

### Rollback Deployment
If a bad release was deployed:

```bash
# 1. Edit .env to use previous release
RELEASE_ID_BLUE=v1.0.0  # Previous known-good version

# 2. Restart affected container
docker compose up -d --force-recreate app_blue

# 3. Verify rollback
curl http://localhost:8080/version
```

### Disable Alerting
If alerts are flooding Slack:

```bash
# Temporarily disable by removing webhook
docker exec alert_watcher sh -c 'export SLACK_WEBHOOK_URL="" && kill -HUP 1'

# Or stop the watcher entirely
docker stop alert_watcher
```

---

## 📞 Escalation Contacts

| Severity | Contact | When to Escalate |
|----------|---------|------------------|
| Low | Team Lead | Recurring issues, pattern of failures |
| Medium | On-Call Engineer | Service degradation >10 minutes |
| High | Engineering Manager | Both pools failing, data loss risk |
| Critical | CTO | Complete outage, security incident |

---

## 📝 Post-Incident Checklist

After resolving any incident:

- [ ] Document timeline of events
- [ ] Identify root cause
- [ ] Record manual actions taken
- [ ] Update this runbook if new procedures were discovered
- [ ] Schedule post-mortem meeting if incident was severe
- [ ] Implement preventive measures
- [ ] Test failover procedures to validate fixes

---

## 🔗 Additional Resources

- [Nginx Upstream Documentation](http://nginx.org/en/docs/http/ngx_http_upstream_module.html)
- [Docker Compose Reference](https://docs.docker.com/compose/compose-file/)
- [Slack Webhook Guide](https://api.slack.com/messaging/webhooks)
- Project README: `README.md`
