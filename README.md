# iExpenses AI Agent

AI-powered expense report analysis bot for Oracle EBS R12, integrated with Slack.

## Features

-   Analyze expense reports from Oracle R12
-   AI-powered compliance checking
-   Risk scoring (0-100 scale)
-   Slack integration with slash commands
-   Email notifications (optional)
-   Detailed reporting

## Quick Start

### Prerequisites

- Python 3.9+
- Oracle EBS R12 access
- Slack workspace (admin access)
- Windows or Linux server

### Installation

1. **Clone the repository**
   bash
   git clone https://github.com/yourusername/iexpenses-ai-agent.git
   cd iexpenses-ai-agent
   

2. **Install dependencies**
   bash
   pip install -r requirements.txt
   

3. **Configure environment**
   bash
   cp config.example.env .env
   # Edit .env with your credentials
   

4. **Run the bot**
    bash
   # Windows
   scripts\start_bot.bat
   
   # Linux
   bash scripts/start_bot.sh
   

## Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [Slack Setup](docs/SLACK_SETUP.md)
- [Oracle Setup](docs/ORACLE_SETUP.md)

## Usage

In Slack, use the slash command:

/analyze-expense 2323


## Architecture


Slack → Python Bot → Oracle R12 DB
                ↓
         AI Analysis
                ↓
         Results to Slack


##  Configuration

Edit .env file:

bash
# Slack Tokens
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_APP_TOKEN=xapp-your-token
SLACK_SIGNING_SECRET=your-secret

# Oracle Database
ORACLE_USER=apps
ORACLE_PASS=your-password
ORACLE_DSN=host:1521/SID


## Sample Output


AI Expense Analysis Results
━━━━━━━━━━━━━━━━━━━━━━━━━━━
Report Number:  EXP-2025-001234
Created By:     John Smith
Approver:       Sarah Johnson
Total Amount:   $12,345.00
Status:         PENDING_MGMT_APPROVAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━


##  Authors

- Your Name - Srinivasa Rao Davuluri

 
