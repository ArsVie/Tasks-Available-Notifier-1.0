import time
import logging
from datetime import datetime
import requests
import json
import os
import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class TryRatingMonitor:
    def __init__(self, config_path='config.json'):
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.session = requests.Session()
        # Implementation 2: Realistic Browser Headers
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        self.notification_sent = False
        
    def load_config(self, config_path):
        """Load configuration from Environment Variables or JSON file"""
        env_config = {
            "tryrating": {
                "email": os.getenv('TRYRATING_EMAIL'),
                "password": os.getenv('TRYRATING_PASSWORD')
            },
            "gmail": {
                "sender_email": os.getenv('GMAIL_SENDER'),
                "app_password": os.getenv('GMAIL_APP_PASSWORD')
            },
            "notification": {
                "recipient_email": os.getenv('NOTIFICATION_EMAIL')
            },
            "settings": {
                "check_interval_minutes": int(os.getenv('CHECK_INTERVAL', '15')),
                "login_url": os.getenv('LOGIN_URL', 'https://tryrating.com/login'),
                "dashboard_url": os.getenv('DASHBOARD_URL', 'https://www.tryrating.com/app/survey/rate')
            }
        }

        if not env_config["tryrating"]["email"] or not env_config["tryrating"]["password"]:
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    return json.load(f)
            else:
                self.create_default_config(config_path)
                print(f"No environment variables found and {config_path} is missing.")
                exit(1)
        return env_config
    
    def create_default_config(self, config_path):
        default_config = {
            "tryrating": {"email": "", "password": ""},
            "gmail": {"sender_email": "", "app_password": ""},
            "notification": {"recipient_email": ""},
            "settings": {
                "check_interval_minutes": 15,
                "login_url": "https://tryrating.com/login",
                "dashboard_url": "https://www.tryrating.com/app/survey/rate"
            }
        }
        with open(config_path, 'w') as f:
            json.dump(default_config, f, indent=4)

    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[logging.FileHandler('tryrating_monitor.log'), logging.StreamHandler()]
        )
        self.logger = logging.getLogger(__name__)

    def login(self):
        try:
            self.logger.info("Attempting to login...")
            login_data = {
                'username': self.config['tryrating']['email'],
                'password': self.config['tryrating']['password']
            }
            # Implementation 4: Intra-action delay (wait 1-3 seconds before POST)
            time.sleep(random.uniform(1, 3))
            
            response = self.session.post(
                self.config['settings']['login_url'],
                data=login_data,
                timeout=30
            )
            if response.status_code == 200:
                self.logger.info("Login successful")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Login failed: {str(e)}")
            return False

    def check_for_tasks(self):
        try:
            # Implementation 4: Intra-action delay (wait 2-5 seconds before checking dashboard)
            time.sleep(random.uniform(2, 5))
            
            response = self.session.get(
                self.config['settings']['dashboard_url'],
                timeout=30
            )
            
            # Implementation 5: Check if session expired (redirected to login)
            if response.url == self.config['settings']['login_url'] or response.status_code == 401:
                self.logger.info("Session expired. Re-authenticating...")
                return "REAUTH"

            if "No more surveys" in response.text:
                self.logger.info("Status: No tasks available")
                return False
            else:
                self.logger.info("Status: TASKS AVAILABLE!")
                return True
        except Exception as e:
            self.logger.error(f"Error checking tasks: {str(e)}")
            return None

    def send_email_notification(self):
        try:
            sender = self.config['gmail']['sender_email']
            recipient = self.config['notification']['recipient_email']
            password = self.config['gmail']['app_password']
            
            msg = MIMEMultipart()
            msg['From'] = sender
            msg['To'] = recipient
            msg['Subject'] = '🎯 TELUS Tasks Available!'
            body = f"Tasks available at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\nhttps://tryrating.com/dashboard"
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(sender, password)
            server.send_message(msg)
            server.quit()
            self.logger.info(f"Email sent to {recipient}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to send email: {str(e)}")
            return False

    def monitor(self):
        self.logger.info("=== Monitor Started (Enhanced Human Mode) ===")
        if not self.login(): return
        
        while True:
            tasks_available = self.check_for_tasks()
            
            # Implementation 5: Handle re-authentication if session dropped
            if tasks_available == "REAUTH":
                if self.login():
                    continue # Retry check immediately after login
                else:
                    self.logger.error("Re-login failed. Waiting for next cycle.")

            if tasks_available is True and not self.notification_sent:
                if self.send_email_notification():
                    self.notification_sent = True
            elif tasks_available is False:
                self.notification_sent = False
            
            # Implementation 1: Randomized Check Intervals
            # Varies the base interval by +/- 20% to avoid rigid patterns
            base_seconds = self.config['settings']['check_interval_minutes'] * 60
            varied_interval = random.randint(int(base_seconds * 0.8), int(base_seconds * 1.2))
            
            self.logger.info(f"Sleeping for {varied_interval // 60}m {varied_interval % 60}s...")
            time.sleep(varied_interval)

if __name__ == "__main__":
    TryRatingMonitor().monitor()
