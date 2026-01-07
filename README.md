# TryRating Task Monitor

A lightweight Python-based monitoring tool that checks TryRating.com for available tasks and sends email notifications.

---

## Prerequisites

* **Python 3.10+**: Required for all scripts.
* **Gmail App Password**: Necessary for sending automated email notifications via SMTP.
* **Dependencies**: Install the following requirements via terminal:
    ```bash
    pip install -r requirements.txt
    ```

---

## Configuration

The monitor can be configured via **Environment Variables** (recommended for security) or a local **`config.json`** file.

### Required Variables
* `TRYRATING_EMAIL`: Login email for TryRating.
* `TRYRATING_PASSWORD`: Login password for TryRating.
* `GMAIL_SENDER`: Gmail address used to send alerts.
* `GMAIL_APP_PASSWORD`: 16-character Google app password.
* `NOTIFICATION_EMAIL`: Recipient email address.

### Setting up a Gmail App Password
To allow the script to send emails, you must generate a dedicated App Password:
1.  Go to your [Google Account](https://myaccount.google.com/).
2.  Navigate to **Security** and ensure **2-Step Verification** is turned on.
3.  Search for or go directly to [App Passwords](https://myaccount.google.com/apppasswords).
4.  Enter a name (e.g., "TryRating Monitor") and click **Create**.
5.  Copy the **16-character code** displayed. This is the value for `GMAIL_APP_PASSWORD` (Verify your code doens't have spaces).

---

## Usage

### 1. Local Monitor (`monitor.py`)
This version is optimized for local execution on a PC or server.
* **Action**: Performs automated logins and checks for tasks using a persistent session.
* **How to run**:
    ```bash
    python monitor.py
    ```
* **Output**: Activity is logged to `tryrating_monitor.log`.

### 2. Cloud/Web Monitor (`monitor_web.py`)
This version includes a Flask server to maintain uptime on cloud platforms like Render.
* **Action**: Runs the monitoring loop in a background thread while providing web endpoints.
* **How to run**:
    ```bash
    python monitor_web.py
    ```
* **Web Endpoints**:
    * `/`: Displays current monitoring status and last check time.
    * `/status`: Returns detailed JSON data regarding task availability.
    * `/health`: Simple endpoint for platform health checks.

---

## Troubleshooting

* **Login Failures**: Verify credentials in `config.json` or environment variables.
* **Email Issues**: Ensure 2-Step Verification is active and the App Password is correct.
* **Intervals**: Default check interval is 15 minutes to avoid rate limiting.
