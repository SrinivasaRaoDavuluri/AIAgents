# Check Oracle iExpenses Status from Slack - Complete Guide

**Never log into Oracle EBS again just to check your expense report status!**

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
```
You in Slack: /expense-status EXP-2025-001234

Bot replies:
Expense Report Status
━━━━━━━━━━━━━━━━━━━━━
Report Number: EXP-2025-001234
Status: Approved
Employee: John Smith
Total Amount: USD 1,234.56
Current Approver: N/A
━━━━━━━━━━━━━━━━━━━━━
```

---

## Time Required

- **Setup:** 15 minutes
- **Testing:** 5 minutes
- **Total:** 20 minutes

---

## Prerequisites

### What You Need:

**Python 3.9+** installed
**Oracle EBS R12** access (apps user)
**Slack workspace** (admin rights to create app)
**Network access** between your PC and Oracle server

### Check You Have:

```bash
# Check Python
python --version  # Should show 3.9 or higher

# Check Oracle access
sqlplus apps/password@host:1521/SID
```

---

## Architecture

```
┌──────────────────┐
│  User in Slack   │
│  Types:          │
│  /expense-status │
│  EXP-123         │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Slack API       │
│  (Cloud)         │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Python Bot      │
│  (Oracle Apps    │
│   Server)        │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Oracle R12 DB   │
│  (localhost)     │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Return Status   │
│  to Slack        │
└──────────────────┘
```

**Benefits of running on Oracle Apps server:**
- Always online (24/7)
- Fast database connection (localhost)
- No firewall issues
- Reliable and secure

---

## Step-by-Step Implementation

---

### STEP 1: Create Slack App (10 min)

#### 1.1 Create New App

1. Go to: https://api.slack.com/apps
2. Click **"Create New App"**
3. Choose **"From scratch"**
4. Fill in:
   - **App Name:** `iExpenses Status Checker`
   - **Workspace:** Choose your workspace
5. Click **"Create App"**

#### 1.2 Add Bot Permissions

1. In left menu, click **"OAuth & Permissions"**
2. Scroll to **"Bot Token Scopes"**
3. Click **"Add an OAuth Scope"**
4. Add these scopes:
   - `chat:write` (send messages)
   - `commands` (receive slash commands)
   - `channels:read` (read channel info)

#### 1.3 Install Bot to Workspace

1. Scroll to top of "OAuth & Permissions" page
2. Click **"Install to Workspace"**
3. Click **"Allow"**
4. **COPY** the **"Bot User OAuth Token"** (starts with `xoxb-`)
5. **SAVE IT** - you'll need this as `SLACK_BOT_TOKEN`

#### 1.4 Enable Socket Mode

1. Left menu → **"Socket Mode"**
2. Toggle **"Enable Socket Mode"** to **ON**
3. In popup:
   - **Token Name:** `iExpenses Socket Token`
   - Click **"Generate"**
4. **COPY** the **"App-Level Token"** (starts with `xapp-`)
5. **SAVE IT** - you'll need this as `SLACK_APP_TOKEN`

#### 1.5 Create Slash Command

1. Left menu → **"Slash Commands"**
2. Click **"Create New Command"**
3. Fill in:
   - **Command:** `/expense-status`
   - **Short Description:** `Check expense report status`
   - **Usage Hint:** `[report_number]`
4. Click **"Save"**

#### 1.6 Get Signing Secret

1. Left menu → **"Basic Information"**
2. Scroll to **"App Credentials"**
3. Find **"Signing Secret"**
4. Click **"Show"**
5. **COPY** the secret
6. **SAVE IT** - you'll need this as `SLACK_SIGNING_SECRET`

** You now have 3 tokens:**
- `SLACK_BOT_TOKEN` (xoxb-...)
- `SLACK_APP_TOKEN` (xapp-...)
- `SLACK_SIGNING_SECRET` (32-char string)

---

### STEP 2: Get Oracle Connection Details (2 min)

You need from your DBA:

| Item | Example | Where to Get |
|---|---|---|
| **Hostname** | 10.20.30.40 | DBA or tnsnames.ora |
| **Port** | 1521 | DBA (usually 1521) |
| **SID** | PROD | DBA or tnsnames.ora |
| **Username** | apps | Standard Oracle user |
| **Password** | ******** | DBA |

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
```
============================================================
  🤖 iExpenses Status Checker Starting...
============================================================

  Commands available:
    /expense-status <report_number>

  Bot is running - press Ctrl+C to stop
============================================================
```

**Bot is now running on Oracle server!**

**Leave this terminal open** - bot runs while this session is active.

---

### STEP 8: Run Bot in Background (Permanent) (2 min)

To keep the bot running even after you log out:

#### Option A: Using `screen` (Recommended)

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

#### Option B: Using `nohup`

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

#### 7.1 Invite Bot to Channel

1. Open Slack
2. Go to any channel (or DM yourself)
3. Type: `/invite @iExpenses Status Checker`
4. Press Enter

#### 7.2 Test the Command

**Find a real expense report number from Oracle:**
```sql
-- In SQL*Plus or SQL Developer
SELECT invoice_num, expense_status_code 
FROM ap_expense_report_headers_all 
WHERE ROWNUM <= 5
ORDER BY creation_date DESC;
```

**In Slack, type:**
```
/expense-status EXP-2025-001234
```

*(Replace with real report number)*

**You'll see:**
```
🔍 Looking up expense report: EXP-2025-001234...
```

**Then:**
```
Expense Report Status

━━━━━━━━━━━━━━━━━━━━━━━━━━━

Report Number: EXP-2025-001234
Status: Approved
Employee: John Smith (12345)
Total Amount: USD 1,234.56

Details:
• Description: Business Travel - March 2025
• Created Date: 2025-03-15
• Week Ending: 2025-03-17
• Source: SelfService
• Line Items: 5

Recent Line Items:
  1. Hotel - USD 500.00 (2025-03-15)
  2. Airfare - USD 400.00 (2025-03-15)
  3. Meals - USD 150.00 (2025-03-16)
  4. Taxi - USD 100.00 (2025-03-16)
  5. Other - USD 84.56 (2025-03-17)

━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**IT WORKS!** 

---

## Understanding the Code

### Main Functions:

**1. `get_expense_status(report_identifier)`**
- Connects to Oracle R12
- Queries expense report tables
- Returns status, amounts, approver

**2. `format_status_message(report_data)`**
- Formats data for Slack
- Adds emojis based on status
- Makes it pretty

**3. `@app.command("/expense-status")`**
- Handles Slack slash command
- Calls Oracle query
- Sends response

### Oracle Tables Used:

```sql
ap_expense_report_headers_all  -- Main report info
ap_expense_report_lines_all    -- Line items
wf_item_activity_statuses      -- Workflow status
wf_notifications               -- Approver info
per_all_people_f               -- Employee names
fnd_user                       -- User data
```

---

## What Each Status Means

| Status Code | Display | Emoji | Meaning |
|---|---|---|---|
| `APPROVED` | Approved | Ready for payment |
| `PAID` | Paid | Payment processed |
| `PENDING_MGMT_APPROVAL` | Pending Manager Approval | Waiting for manager |
| `PENDING_PAYABLES_APPROVAL` | Pending Payables Approval | Waiting for AP team |
| `REJECTED` | Rejected | Report rejected |
| `SAVED` | Saved (Draft) | Not submitted yet |
| `SUBMIT` | Submitted | In approval workflow |
| `WITHDRAWN` | Withdrawn | Employee withdrew |
| `PEND_HOLD` | On Hold | Temporarily paused |

---

## Troubleshooting

### Problem: "Bot doesn't respond in Slack"

**Solution:**
```bash
# Check if bot is running
ps aux | grep iexpenses_status_bot.py

# Check screen session
screen -ls

# Reattach to see output
screen -r iexpenses-bot

# Check for errors in logs
tail -f /home/applmgr/scripts/iexpenses-status/bot.log
```

### Problem: "Oracle connection failed"

**Solution:**
```bash
# On Oracle server, test connection
sqlplus apps/password@localhost:1521/PROD

# Or try without localhost
sqlplus apps/password

# Check tnsnames.ora
cat $ORACLE_HOME/network/admin/tnsnames.ora
```

### Problem: "Python packages not found"

**Solution:**
```bash
# Reinstall packages
python3 -m pip install slack-sdk slack-bolt cx_Oracle --user

# Check installation
python3 -c "import slack_bolt; import cx_Oracle; print('OK')"

# Check pip path
python3 -m pip show slack-bolt
```

### Problem: "Screen session lost"

**Solution:**
```bash
# List all screens
screen -ls

# If bot screen is gone, restart it
screen -S iexpenses-bot
/home/applmgr/scripts/iexpenses-status/start_bot.sh
# Ctrl+A, D to detach
```

### Problem: "Bot stops after server reboot"

**Solution:**
```bash
# Check crontab is set
crontab -l

# Add if missing
crontab -e
# Add: @reboot sleep 60 && /usr/bin/screen -dmS iexpenses-bot /home/applmgr/scripts/iexpenses-status/start_bot.sh

# Test by rebooting (ask your admin)
```

### Problem: "Permission denied"

**Solution:**
```bash
# Make script executable
chmod +x /home/applmgr/scripts/iexpenses-status/start_bot.sh

# Check file ownership
ls -la /home/applmgr/scripts/iexpenses-status/

# Should be owned by applmgr
```

---

## Bot Management Commands

### Check Bot Status

```bash
# See if bot is running
ps aux | grep iexpenses_status_bot.py

# Check screen sessions
screen -ls

# View bot output
screen -r iexpenses-bot
```

### Restart Bot

```bash
# Stop bot (if running in screen)
screen -r iexpenses-bot
# Press Ctrl+C
exit

# Start again
screen -S iexpenses-bot
/home/applmgr/scripts/iexpenses-status/start_bot.sh
# Ctrl+A, D to detach
```

### View Logs

```bash
# If using nohup
tail -f /home/applmgr/scripts/iexpenses-status/bot.log

# If using screen
screen -r iexpenses-bot
```

### Stop Bot

```bash
# Find process ID
ps aux | grep iexpenses_status_bot.py

# Kill the process
kill <PID>

# Or if in screen
screen -r iexpenses-bot
# Press Ctrl+C
exit
```

---

## Sample Output Examples

### Example 1: Approved Report
```
Expense Report Status
Report Number: EXP-2025-001234
Status: Approved
Total Amount: USD 1,234.56
```

### Example 2: Pending Approval
```
Expense Report Status
Report Number: EXP-2025-001235
Status: Pending Manager Approval
Current Approver: Sarah Johnson
Total Amount: USD 2,345.67
```

### Example 3: Rejected Report
```
Expense Report Status
Report Number: EXP-2025-001236
Status: Rejected
Total Amount: USD 500.00
```

---

## Next Steps - Enhancements

### Add More Features:

1. **Search by Employee**
   ```
   /my-expenses
   → Shows all your expense reports
   ```

2. **Search by Date Range**
   ```
   /expenses-last-month
   → Shows last month's reports
   ```

3. **Team Reports (Managers)**
   ```
   /team-expenses
   → Shows pending reports for approval
   ```

4. **Notifications**
   - Auto-notify when status changes
   - Alert when report is approved
   - Remind about pending submissions

---

## Complete File List

```
iexpenses-status-checker/
├── README.md                    ← This guide
├── iexpenses_status_bot.py      ← Main code
├── requirements.txt             ← Dependencies
├── .env.example                ← Config template
└── .gitignore                  ← Git protection
```

---

## Security Best Practices

1.  Use environment variables (not hardcoded)
2.  Never commit `.env` file to Git
3.  Use read-only database user (apps is fine)
4.  Run bot with least privilege
5.  Monitor access logs

---

## Resources

- **Slack API Docs:** https://api.slack.com/
- **cx_Oracle Docs:** https://cx-oracle.readthedocs.io/
- **Oracle R12 Docs:** https://docs.oracle.com/

---

## Pro Tips

1. **Test with real report numbers** - Don't use test data
2. **Start simple** - Get basic status working first
3. **Add features gradually** - Don't overcomplicate
4. **Monitor logs** - Check console for errors
5. **Ask users for feedback** - Improve based on usage


## Quick Reference - Common Commands

### On Oracle Server:

```bash
# Check bot status
screen -ls
ps aux | grep iexpenses_status_bot.py

# View bot output
screen -r iexpenses-bot

# Restart bot
screen -r iexpenses-bot
# Ctrl+C to stop
exit
screen -S iexpenses-bot
/home/applmgr/scripts/iexpenses-status/start_bot.sh
# Ctrl+A, D to detach

# Check logs
tail -f /home/applmgr/scripts/iexpenses-status/bot.log

# View crontab
crontab -l
```

### In Slack:

```bash
# Invite bot
/invite @iExpenses Status Checker

# Check status
/expense-status EXP-2025-001234
/expense-status 2323
```
