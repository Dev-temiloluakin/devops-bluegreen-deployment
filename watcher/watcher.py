#!/usr/bin/env python3
"""
Nginx Log Watcher with Slack Alerting
Monitors Nginx access logs in real-time and sends alerts on:
1. Pool failover events (Blue -> Green or Green -> Blue)
2. High error rates (5xx responses exceeding threshold)
"""

import os
import re
import time
import json
import requests
from collections import deque
from datetime import datetime, timedelta


class LogWatcher:
    """Monitors Nginx logs and triggers Slack alerts"""
    
    def __init__(self):
        # Load configuration from environment variables
        self.log_file = os.getenv('LOG_FILE', '/logs/access.log')
        self.slack_webhook = os.getenv('SLACK_WEBHOOK_URL')
        self.active_pool = os.getenv('ACTIVE_POOL', 'blue')
        self.error_threshold = float(os.getenv('ERROR_RATE_THRESHOLD', '2'))
        self.window_size = int(os.getenv('WINDOW_SIZE', '200'))
        self.cooldown_sec = int(os.getenv('ALERT_COOLDOWN_SEC', '300'))
        self.operator_name = os.getenv('OPERATOR_NAME', 'Akinbile Terdo')
        
        # State tracking
        self.last_seen_pool = self.active_pool
        self.request_window = deque(maxlen=self.window_size)
        self.last_alerts = {}  # Track last alert time by type
        
        # Validate configuration
        if not self.slack_webhook:
            print("WARNING: SLACK_WEBHOOK_URL not set. Alerts will be logged only.")
        
        print(f"🚀 Log Watcher Started")
        print(f"   Operator: {self.operator_name}")
        print(f"   Log File: {self.log_file}")
        print(f"   Active Pool: {self.active_pool}")
        print(f"   Error Threshold: {self.error_threshold}%")
        print(f"   Window Size: {self.window_size} requests")
        print(f"   Alert Cooldown: {self.cooldown_sec}s")
        print("-" * 60)
    
    def parse_log_line(self, line):
        """
        Extract key fields from Nginx log line
        Returns dict with pool, upstream_status, etc.
        """
        try:
            # Extract pool from log line
            pool_match = re.search(r'pool=(\w+)', line)
            pool = pool_match.group(1) if pool_match else None
            
            # Extract upstream status (could be comma-separated for retries)
            status_match = re.search(r'upstream_status=([\d,\s]+)', line)
            upstream_status = status_match.group(1) if status_match else None
            
            # Extract upstream address
            upstream_match = re.search(r'upstream=([\d\.:,\s]+)', line)
            upstream = upstream_match.group(1) if upstream_match else None
            
            # Extract request time
            req_time_match = re.search(r'request_time=([\d\.]+)', line)
            request_time = float(req_time_match.group(1)) if req_time_match else 0
            
            return {
                'pool': pool,
                'upstream_status': upstream_status,
                'upstream': upstream,
                'request_time': request_time,
                'timestamp': datetime.now()
            }
        except Exception as e:
            print(f"Error parsing log line: {e}")
            return None
    
    def is_error_status(self, upstream_status):
        """Check if upstream status indicates a 5xx error"""
        if not upstream_status:
            return False
        
        # Handle comma-separated status codes (from retries)
        statuses = upstream_status.replace(' ', '').split(',')
        for status in statuses:
            if status.startswith('5'):
                return True
        return False
    
    def calculate_error_rate(self):
        """Calculate error rate over the sliding window"""
        if not self.request_window:
            return 0.0
        
        error_count = sum(1 for req in self.request_window if req.get('is_error', False))
        total_count = len(self.request_window)
        
        return (error_count / total_count) * 100 if total_count > 0 else 0.0
    
    def can_send_alert(self, alert_type):
        """Check if enough time has passed since last alert of this type"""
        last_time = self.last_alerts.get(alert_type)
        if not last_time:
            return True
        
        elapsed = (datetime.now() - last_time).total_seconds()
        return elapsed >= self.cooldown_sec
    
    def send_slack_alert(self, message, alert_type, color="warning"):
        """Send formatted alert to Slack"""
        if not self.slack_webhook:
            print(f"📢 ALERT [{alert_type}]: {message}")
            return
        
        # Check cooldown
        if not self.can_send_alert(alert_type):
            print(f"⏸️  Alert throttled: {alert_type} (cooldown active)")
            return
        
        # Color coding
        colors = {
            "danger": "#ff0000",   # Red for errors
            "warning": "#ffa500",  # Orange for warnings
            "good": "#00ff00"      # Green for recovery
        }
        
        payload = {
            "attachments": [{
                "color": colors.get(color, "#ffa500"),
                "title": f"🚨 {alert_type}",
                "text": message,
                "footer": f"DevOps Monitoring | Operator: {self.operator_name}",
                "ts": int(time.time())
            }]
        }
        
        try:
            response = requests.post(
                self.slack_webhook,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                print(f"✅ Slack alert sent: {alert_type}")
                self.last_alerts[alert_type] = datetime.now()
            else:
                print(f"❌ Slack alert failed: {response.status_code}")
        
        except Exception as e:
            print(f"❌ Error sending Slack alert: {e}")
    
    def check_failover(self, current_pool):
        """Detect and alert on pool failover events"""
        if current_pool and current_pool != self.last_seen_pool:
            message = (
                f"🔄 *Failover Detected*\n\n"
                f"*Previous Pool:* `{self.last_seen_pool.upper()}`\n"
                f"*Current Pool:* `{current_pool.upper()}`\n"
                f"*Timestamp:* {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"*Detected by:* {self.operator_name}\n\n"
                f"⚠️ _Action Required: Check health of {self.last_seen_pool.upper()} pool_"
            )
            
            self.send_slack_alert(message, "Failover Event", "warning")
            self.last_seen_pool = current_pool
    
    def check_error_rate(self):
        """Check if error rate exceeds threshold and alert"""
        error_rate = self.calculate_error_rate()
        
        print(f"🔍 DEBUG: Error rate={error_rate:.2f}%, Threshold={self.error_threshold}%, Should alert={error_rate > self.error_threshold}")

        if error_rate > self.error_threshold:
            message = (
                f"⚠️ *High Error Rate Detected*\n\n"
                f"*Current Error Rate:* `{error_rate:.2f}%`\n"
                f"*Threshold:* `{self.error_threshold}%`\n"
                f"*Window Size:* {len(self.request_window)} requests\n"
                f"*Timestamp:* {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"*Detected by:* {self.operator_name}\n\n"
                f"🔍 _Action Required: Investigate upstream service health_"
            )
            
            self.send_slack_alert(message, "High Error Rate", "danger")
    
    def tail_logs(self):
        """Tail Nginx logs and process each line in real-time"""
        print("📊 Starting log monitoring...")
        
        try:
            # Wait for log file to exist
            while not os.path.exists(self.log_file):
                print(f"⏳ Waiting for log file: {self.log_file}")
                time.sleep(5)
            
            print(f"✅ Log file found: {self.log_file}")
            
            # Open log file
            with open(self.log_file, 'r') as f:
                # Try to move to end of file (skip existing logs)
                # If file is not seekable (like /dev/stdout), start from beginning
                try:
                    f.seek(0, 2)
                    print("📍 Seeking to end of log file (monitoring new entries only)")
                except (IOError, OSError):
                    print("📍 Log file not seekable (stdout/stderr) - monitoring from current position")
                
                while True:
                    line = f.readline()
                    
                    if not line:
                        time.sleep(0.1)  # Wait for new lines
                        continue
                    
                    # Parse log line
                    parsed = self.parse_log_line(line)
                    if not parsed or not parsed['pool']:
                        continue
                    
                    # Track request in sliding window
                    is_error = self.is_error_status(parsed['upstream_status'])
                    parsed['is_error'] = is_error
                    self.request_window.append(parsed)
                    
                    # Check for failover
                    self.check_failover(parsed['pool'])
                    
                    # Check error rate (only if window is full)
                    if len(self.request_window) >= self.window_size:
                        self.check_error_rate()
                    
                    # Print status every 50 requests
                    if len(self.request_window) % 50 == 0:
                        error_rate = self.calculate_error_rate()
                        print(f"📈 Stats - Pool: {parsed['pool']}, "
                              f"Error Rate: {error_rate:.2f}%, "
                              f"Requests: {len(self.request_window)}")
        
        except KeyboardInterrupt:
            print("\n👋 Log watcher stopped by user")
        except Exception as e:
            print(f"❌ Fatal error: {e}")
            raise


def main():
    """Main entry point"""
    watcher = LogWatcher()
    watcher.tail_logs()


if __name__ == '__main__':
    main()
