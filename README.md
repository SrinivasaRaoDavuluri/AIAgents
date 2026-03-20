# Check Oracle iExpenses Status from Slack - Complete Guide

Never log into Oracle EBS again just to check your expense report status!

This guide shows you how to build a Slack bot that lets you check expense report status directly from Slack chat.

---

## What You'll Build

**Before:**
1. Log into Oracle EBS
2. Navigate to iExpenses
3. Search for report
4. Check status
5. Log out

**After:**

You in Slack: `/expense-status EXP-2025-001234`

Bot replies:
```text
Expense Report Status
--------------------------------------------
Report Number: EXP-2025-001234
Status: Approved
Employee: John Smith
Total Amount: USD 1,234.56
Current Approver: N/A
--------------------------------------------
```

---

## Prerequisites

### What You Need:

- Python 3.9+ installed
- Oracle EBS R12 access (apps user)
- Slack workspace (admin rights to create app)
- Network access between your PC and Oracle server

### Check You Have:

```bash
# Check Python
python --version  # Should show 3.9 or higher

# Check Oracle access
sqlplus apps/password@host:1521/SID
```

---

## Architecture

```text
+------------------+
|  User in Slack   |
|  Types:          |
|  /expense-status |
|  EXP-123         |
+--------+---------+
         |
         v
+------------------+
|  Slack API       |
|  (Cloud)         |
+--------+---------+
         |
         v
+------------------+
|  Python Bot      |
|  (Oracle Apps    |
|   Server)        |
+--------+---------+
         |
         v
+------------------+
|  Oracle R12 DB   |
|  (localhost)     |
+--------+---------+
         |
         v
+------------------+
|  Return Status   |
|  to Slack        |
+------------------+
```

**Benefits of running on Oracle Apps server:**
- Always online (24/7)
- Fast database connection (localhost)
- No firewall issues
- Reliable and secure

---

## Step-by-Step Implementation

### STEP 1: Create Slack App (10 min)

#### 1.1 Create New App

1. Go to: https://api.slack.com/apps
2. Click "Create New App"
3. Choose "From scratch"
4. Fill in:
   - App Name: `iExpenses Status Checker`
   - Workspace: Choose your workspace
5. Click "Create App"

#### 1.2 Add Bot Permissions

1. In left menu, click "OAuth & Permissions"
2. Scroll to "Bot Token Scopes"
3. Click "Add an OAuth Scope"
4. Add these scopes:
   - `chat:write` (send messages)
   - `commands` (receive slash commands)
   - `channels:read` (read channel info)

#### 1.3 Install Bot to Workspace

1. Scroll to top of "OAuth & Permissions" page
2. Click "Install to Workspace"
3. Click "Allow"
4. **COPY** the "Bot User OAuth Token" (starts with `xoxb-`)
5. **SAVE IT** - you'll need this as `SLACK_BOT_TOKEN`

#### 1.4 Enable Socket Mode

1. Left menu -> "Socket Mode"
2. Toggle "Enable Socket Mode" to **ON**
3. In popup:
   - Token Name: `iExpenses Socket Token`
   - Click "Generate"
4. **COPY** the "App-Level Token" (starts with `xapp-`)
5. **SAVE IT** - you'll need this as `SLACK_APP_TOKEN`

#### 1.5 Create Slash Command

1. Left menu -> "Slash Commands"
2. Click "Create New Command"
3. Fill in:
   - Command: `/expense-status`
   - Short Description: `Check expense report status`
   - Usage Hint: `[report_number]`
4. Click "Save"

#### 1.6 Get Signing Secret

1. Left menu -> "Basic Information"
2. Scroll to "App Credentials"
3. Find "Signing Secret"
4. Click "Show"
5. **COPY** the secret
6. **SAVE IT** - you'll need this as `SLACK_SIGNING_SECRET`

**You now have 3 tokens:**
- `SLACK_BOT_TOKEN` (xoxb-...)
- `SLACK_APP_TOKEN` (xapp-...)
- `SLACK_SIGNING_SECRET` (32-char string)

---

### STEP 2: Get Oracle Connection Details (2 min)

You need from your DBA:

| Item | Example | Where to Get |
|------|---------|--------------|
| Hostname | 10.20.30.40 | DBA or tnsnames.ora |
| Port | 1521 | DBA (usually 1521) |
| SID | PROD | DBA or tnsnames.ora |
| Username | apps | Standard Oracle user |
| Password | ******** | DBA |

**Format:** `hostname:port/SID`

**Example:** `10.20.30.40:1521/PROD`

**Test it works:**
```bash
sqlplus apps/password@10.20.30.40:1521/PROD
```

---

### STEP 3: Install Python Packages (1 min)

```bash
pip install slack-sdk slack-bolt cx_Oracle
```

**Verify:**
```bash
python -c "import slack_bolt; print('Slack packages installed')"
python -c "import cx_Oracle; print('Oracle package installed')"
```

---

### STEP 4: Upload Files to Oracle Apps Server (3 min)

#### 4.1 Connect to Oracle Server

```bash
# From your laptop, connect via SSH
ssh applmgr@your-oracle-server
```

#### 4.2 Create Directory

```bash
# As applmgr user
mkdir -p /home/applmgr/scripts/iexpenses-status
cd /home/applmgr/scripts/iexpenses-status
```

#### 4.3 Upload Python Script

**Option 1: Using WinSCP or FileZilla**
- Connect to server as `applmgr`
- Upload `iexpenses_status_bot.py` to `/home/applmgr/scripts/iexpenses-status/`

**Option 2: Using SCP from your laptop**
```bash
scp iexpenses_status_bot.py applmgr@your-server:/home/applmgr/scripts/iexpenses-status/
```

**Option 3: Create file directly on server**
```bash
# On Oracle server as applmgr
nano /home/applmgr/scripts/iexpenses-status/iexpenses_status_bot.py
# Paste the code from iexpenses_status_bot.py
# Press Ctrl+X, then Y, then Enter to save
```

---

### STEP 5: Install Python Packages on Server (2 min)

```bash
# SSH to Oracle server as applmgr
ssh applmgr@your-oracle-server

# Check Python version
python3 --version
# Should be 3.9 or higher

# Install packages (use --user flag)
python3 -m pip install slack-sdk slack-bolt cx_Oracle --user

# Verify installation
python3 -c "import slack_bolt; print('Slack packages installed')"
python3 -c "import cx_Oracle; print('Oracle package installed')"
```

**If pip is not installed:**
```bash
# Download get-pip.py
curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py

# Install pip for your user
python3 get-pip.py --user

# Now install packages
python3 -m pip install slack-sdk slack-bolt cx_Oracle --user
```

---

### STEP 6: Create Startup Script with Environment Variables (3 min)

Create a startup script that sets environment variables and runs the bot:

```bash
# Create startup script
cat > /home/applmgr/scripts/iexpenses-status/start_bot.sh << 'EOF'
#!/bin/bash

# Set environment variables
export SLACK_BOT_TOKEN="xoxb-your-bot-token-here"
export SLACK_APP_TOKEN="xapp-your-app-token-here"
export SLACK_SIGNING_SECRET="your-signing-secret-here"
export ORACLE_USER="apps"
export ORACLE_PASS="your-oracle-password"
export ORACLE_DSN="localhost:1521/PROD"

# Run the bot
cd /home/applmgr/scripts/iexpenses-status
python3 iexpenses_status_bot.py
EOF

# Make it executable
chmod +x /home/applmgr/scripts/iexpenses-status/start_bot.sh
```

**Important: Edit the script with your actual tokens!**

```bash
nano /home/applmgr/scripts/iexpenses-status/start_bot.sh
# Update all the token values
# Save: Ctrl+X, Y, Enter
```

---

### STEP 7: Test the Bot (1 min)

```bash
# Run the startup script
/home/applmgr/scripts/iexpenses-status/start_bot.sh
```

**You should see:**
```text
============================================================
  iExpenses Status Checker Starting...
============================================================

  Commands available:
    /expense-status <report_number>

  Bot is running - press Ctrl+C to stop
============================================================
```

**Bot is now running on Oracle server!**

Leave this terminal open - bot runs while this session is active.

---

### STEP 8: Run Bot in Background (Permanent) (2 min)

To keep the bot running even after you log out:

#### Option A: Using screen (Recommended)

```bash
# Start a screen session
screen -S iexpenses-bot

# Run the bot
/home/applmgr/scripts/iexpenses-status/start_bot.sh

# Detach from screen (bot keeps running)
# Press: Ctrl+A, then D

# You can now log out - bot continues running
```

**To check on the bot later:**
```bash
# List screen sessions
screen -ls

# Reattach to see bot output
screen -r iexpenses-bot

# Detach again: Ctrl+A, then D
```

**To stop the bot:**
```bash
# Attach to screen
screen -r iexpenses-bot

# Press Ctrl+C to stop bot

# Exit screen
exit
```

#### Option B: Using nohup

```bash
# Run in background
nohup /home/applmgr/scripts/iexpenses-status/start_bot.sh > /home/applmgr/scripts/iexpenses-status/bot.log 2>&1 &

# Check it's running
ps aux | grep iexpenses_status_bot.py

# View logs
tail -f /home/applmgr/scripts/iexpenses-status/bot.log
```

---

### STEP 9: Auto-Start on Server Reboot (Optional) (2 min)

To automatically start bot when server reboots:

```bash
# Edit crontab
crontab -e

# Add this line at the end:
@reboot sleep 60 && /usr/bin/screen -dmS iexpenses-bot /home/applmgr/scripts/iexpenses-status/start_bot.sh

# Save and exit
# ESC, :wq, Enter (if using vi)
# Ctrl+X, Y, Enter (if using nano)

# Verify crontab
crontab -l
```

**Now bot will auto-start after server reboots!**

---

### STEP 10: Test in Slack (2 min)

#### 10.1 Invite Bot to Channel

1. Open Slack
2. Go to any channel (or DM yourself)
3. Type: `/invite @iExpenses Status Checker`
4. Press Enter

#### 10.2 Test the Command

**Find a real expense report number from Oracle:**

```sql
-- In SQL*Plus or SQL Developer
SELECT invoice_num, expense_status_code 
FROM ap_expense_report_headers_all 
WHERE ROWNUM <= 5
ORDER BY creation_date DESC;
```

**In Slack, type:**
```text
/expense-status EXP-2025-001234
```
(Replace with real report number)

**You'll see:**
```text
Looking up expense report: EXP-2025-001234...
```

**Then:**
```text
Expense Report Status

--------------------------------------------

Report Number: EXP-2025-001234
Status: Approved
Employee: John Smith (12345)
Total Amount: USD 1,234.56

--------------------------------------------
```

**IT WORKS!**

---

## Oracle Tables Used

The bot queries these standard Oracle R12 tables:

- `ap_expense_report_headers_all` - Main report info
- `ap_expense_report_lines_all` - Line items
- `wf_item_activity_statuses` - Workflow status
- `wf_notifications` - Approver info
- `per_all_people_f` - Employee names
- `fnd_user` - User data

---

## Status Codes Explained

| Code | Display | Meaning |
|------|---------|---------|
| APPROVED | Approved | Ready for payment |
| PAID | Paid | Payment complete |
| PENDING_MGMT_APPROVAL | Pending Manager Approval | Waiting for manager |
| REJECTED | Rejected | Report rejected |
| SAVED | Draft | Not submitted |

---

## Troubleshooting

### Bot Not Responding in Slack?

```bash
# Check if running
ps aux | grep iexpenses_status_bot.py

# Check screen session
screen -ls

# View output
screen -r iexpenses-bot
```

### Oracle Connection Error?

```bash
# Test connection
sqlplus apps/password@localhost:1521/PROD

# Check DSN in start_bot.sh
nano start_bot.sh
```

### Python Package Not Found?

```bash
# Reinstall
python3 -m pip install slack-sdk slack-bolt cx_Oracle --user

# Verify
python3 -c "import slack_bolt; print('OK')"
```

---

## Managing the Bot

**Check status:**
```bash
screen -ls
ps aux | grep iexpenses_status_bot.py
```

**Restart bot:**
```bash
screen -r iexpenses-bot
# Ctrl+C to stop
exit
screen -S iexpenses-bot
./start_bot.sh
# Ctrl+A, D to detach
```

**Stop bot:**
```bash
screen -r iexpenses-bot
# Ctrl+C
exit
```

---

## Enhancements You Can Add

### 1. Search by Employee
```python
@app.command("/my-expenses")
def handle_my_expenses(ack, command, say):
    # Query all reports for user
    # Show list
```

### 2. Pending Reports (for Managers)
```python
@app.command("/pending-approvals")
def handle_pending(ack, command, say):
    # Query reports waiting for approval
    # Show list
```

### 3. Date Range Search
```python
@app.command("/expenses-this-month")
def handle_month(ack, command, say):
    # Query reports from this month
    # Show summary
```

---

## Benefits

**Before:**
- Log into Oracle EBS
- Navigate to iExpenses
- Search for report
- Check status
- Log out

**After:**
- Type `/expense-status EXP-123` in Slack
- Get instant status

**Time saved:** Approximately 2 minutes per check x multiple times per day = hours per week!

---

## Conclusion

You now have a working Slack bot that checks Oracle iExpenses status in real-time!

**Next steps:**
1. Share with your team
2. Gather feedback
3. Add more features
4. Enjoy the time savings!

---

## Complete Code

Get the complete code on GitHub: https://github.com/SrinivasaRaoDavuluri/iExpenses-AI-Agent.git

---

## Questions?

Leave a comment below 

**Happy automating!**

---

*Built with love for Oracle EBS R12 users*
