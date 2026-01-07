import time
import logging
from datetime import datetime
import json
import os
from flask import Flask, jsonify
import threading
import requests

app = Flask(__name__)

class TryRatingMonitor:
    def __init__(self, config_path='config.json'):
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.session = requests.Session()
        self.last_status = None
        self.notification_sent = False
        self.last_check_time = None
        self.is_running = False
        self.status_message = "Starting up..."
        
    def load_config(self, config_path='config.json'):
        """Load configuration from environment variables or JSON file"""
        # Check if running in cloud (environment variables set)
        if os.getenv('TRYRATING_EMAIL'):
            print("Loading config from environment variables")
            return {
                "tryrating": {
                    "email": os.getenv('TRYRATING_EMAIL'),
                    "password": os.getenv('TRYRATING_PASSWORD')
                },
                "gmail": {
                    "sender_email": os.getenv('GMAIL_SENDER'),
                    "app_password": os.getenv('GMAIL_APP_PASSWORD', '')
                },
                "notification": {
                    "recipient_email": os.getenv('NOTIFICATION_EMAIL')
                },
                "settings": {
                    "check_interval_minutes": int(os.getenv('CHECK_INTERVAL', '15')),
                    "login_url": os.getenv('LOGIN_URL', 'https://tryrating.com/login'),
                    "dashboard_url": os.getenv('DASHBOARD_URL', 'https://tryrating.com/dashboard')
                }
            }
        
        # Otherwise load from config.json (local development)
        if not os.path.exists(config_path):
            self.create_default_config(config_path)
            print(f"Created default config file at {config_path}. Please fill in your details.")
            exit(1)
        
        with open(config_path, 'r') as f:
            return json.load(f)
    
    def create_default_config(self, config_path):
        """Create a default configuration file"""
        default_config = {
            "tryrating": {
                "email": "your_tryrating_email@example.com",
                "password": "your_tryrating_password"
            },
            "gmail": {
                "sender_email": "your_gmail@gmail.com",
                "app_password": "your_16_char_app_password"
            },
            "notification": {
                "recipient_email": "your_gmail@gmail.com"
            },
            "settings": {
                "check_interval_minutes": 15,
                "login_url": "https://tryrating.com/login",
                "dashboard_url": "https://tryrating.com/dashboard"
            }
        }
        with open(config_path, 'w') as f:
            json.dump(default_config, f, indent=4)
    
    def setup_logging(self):
        """Setup logging to file"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('tryrating_monitor.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def login(self):
        """Login to TryRating"""
        try:
            self.logger.info("Attempting to login...")
            
            # Post login credentials
            login_data = {
                'username': self.config['tryrating']['email'],
                'password': self.config['tryrating']['password']
            }
            
            response = self.session.post(
                self.config['settings']['login_url'],
                data=login_data,
                headers={'User-Agent': 'Mozilla/5.0'},
                timeout=30
            )
            
            if response.status_code == 200:
                self.logger.info("Login successful")
                return True
            else:
                self.logger.error(f"Login failed with status code: {response.status_code}")
                return False
            
        except Exception as e:
            self.logger.error(f"Login failed: {str(e)}")
            return False
    
    def check_for_tasks(self):
        """Check if tasks are available"""
        try:
            # Get dashboard page
            response = self.session.get(
                self.config['settings']['dashboard_url'],
                headers={'User-Agent': 'Mozilla/5.0'},
                timeout=30
            )
            
            if response.status_code != 200:
                self.logger.error(f"Dashboard request failed: {response.status_code}")
                return None
            
            page_content = response.text
            
            # Check for "No more surveys" text
            if "No more surveys" in page_content:
                self.logger.info("Status: No tasks available")
                self.status_message = "No tasks available"
                return False
            else:
                self.logger.info("Status: TASKS AVAILABLE!")
                self.status_message = "TASKS AVAILABLE!"
                return True
                
        except Exception as e:
            self.logger.error(f"Error checking for tasks: {str(e)}")
            self.status_message = f"Error: {str(e)}"
            return None
    
    def send_email_notification(self):
        """Send email notification when tasks are available"""
        try:
            # Check if SendGrid is configured
            sendgrid_key = os.getenv('SENDGRID_API_KEY')
            
            if sendgrid_key:
                return self._send_via_sendgrid(sendgrid_key)
            else:
                return self._send_via_smtp()
                
        except Exception as e:
            self.logger.error(f"Failed to send email: {str(e)}")
            return False
    
    def _send_via_sendgrid(self, api_key):
        """Send email via SendGrid API"""
        try:
            sender = self.config['gmail']['sender_email']
            recipient = self.config['notification']['recipient_email']
            
            url = "https://api.sendgrid.com/v3/mail/send"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "personalizations": [{
                    "to": [{"email": recipient}],
                    "subject": "🎯 TELUS Tasks Available on TryRating!"
                }],
                "from": {"email": sender},
                "content": [{
                    "type": "text/plain",
                    "value": f"""Tasks are now available on TryRating.com!

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Log in to claim your tasks:
https://tryrating.com/dashboard

---
This is an automated notification from your TryRating Monitor."""
                }]
            }
            
            response = requests.post(url, headers=headers, json=data, timeout=10)
            
            if response.status_code == 202:
                self.logger.info(f"Email notification sent via SendGrid to {recipient}")
                return True
            else:
                self.logger.error(f"SendGrid error: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            self.logger.error(f"SendGrid failed: {str(e)}")
            return False
    
    def _send_via_smtp(self):
        """Send email via SMTP (fallback, won't work on Render free tier)"""
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            sender = self.config['gmail']['sender_email']
            recipient = self.config['notification']['recipient_email']
            password = self.config['gmail']['app_password']
            
            msg = MIMEMultipart()
            msg['From'] = sender
            msg['To'] = recipient
            msg['Subject'] = '🎯 TELUS Tasks Available on TryRating!'
            
            body = f"""
Tasks are now available on TryRating.com!

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Log in to claim your tasks:
https://tryrating.com/dashboard

---
This is an automated notification from your TryRating Monitor.
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(sender, password)
            server.send_message(msg)
            server.quit()
            
            self.logger.info(f"Email notification sent via SMTP to {recipient}")
            return True
            
        except Exception as e:
            self.logger.error(f"SMTP failed (expected on Render free tier): {str(e)}")
            return False
    
    def monitor(self):
        """Main monitoring loop"""
        self.logger.info("=== TryRating Monitor Started ===")
        self.logger.info(f"Check interval: {self.config['settings']['check_interval_minutes']} minutes")
        self.is_running = True
        
        # Initial login
        if not self.login():
            self.logger.error("Initial login failed")
            self.status_message = "Initial login failed"
        
        try:
            while self.is_running:
                try:
                    # Check for tasks
                    tasks_available = self.check_for_tasks()
                    self.last_check_time = datetime.now()
                    
                    # If we got a login redirect or error, try logging in again
                    if tasks_available is None:
                        self.logger.info("Attempting to re-login...")
                        if not self.login():
                            self.logger.error("Re-login failed, waiting 5 minutes...")
                            time.sleep(300)
                            continue
                        # Try checking again after login
                        tasks_available = self.check_for_tasks()
                        self.last_check_time = datetime.now()
                    
                    # Send notification if tasks just became available
                    if tasks_available and not self.notification_sent:
                        self.logger.info("Tasks detected! Sending notification...")
                        if self.send_email_notification():
                            self.notification_sent = True
                    
                    # Reset notification flag if no tasks
                    if not tasks_available:
                        self.notification_sent = False
                    
                    # Wait before next check
                    wait_seconds = self.config['settings']['check_interval_minutes'] * 60
                    self.logger.info(f"Next check in {self.config['settings']['check_interval_minutes']} minutes...")
                    time.sleep(wait_seconds)
                    
                except Exception as e:
                    self.logger.error(f"Error in monitoring loop: {str(e)}")
                    self.status_message = f"Error: {str(e)}"
                    time.sleep(60)
                    
        except KeyboardInterrupt:
            self.logger.info("Monitor stopped by user")
        finally:
            self.session.close()
            self.logger.info("=== TryRating Monitor Stopped ===")
            self.is_running = False

# Global monitor instance
monitor = TryRatingMonitor()

@app.route('/')
def index():
    """Health check endpoint - required for Render free tier"""
    return jsonify({
        "status": "running",
        "service": "TryRating Task Monitor",
        "is_monitoring": monitor.is_running,
        "last_check": monitor.last_check_time.isoformat() if monitor.last_check_time else None,
        "current_status": monitor.status_message,
        "check_interval_minutes": monitor.config['settings']['check_interval_minutes']
    })

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({"status": "healthy"})

@app.route('/status')
def status():
    """Detailed status endpoint"""
    return jsonify({
        "is_running": monitor.is_running,
        "last_check_time": monitor.last_check_time.isoformat() if monitor.last_check_time else None,
        "last_status": monitor.status_message,
        "notification_sent": monitor.notification_sent
    })

def start_monitor():
    """Start the monitor in a background thread"""
    monitor.monitor()

if __name__ == "__main__":
    # Start monitoring in a separate thread
    monitor_thread = threading.Thread(target=start_monitor, daemon=True)
    monitor_thread.start()
    
    # Start Flask web server
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
