"""
iExpenses Status Checker for Oracle R12
Check expense report status from Slack
"""

import os
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
import cx_Oracle

# Initialize Slack app
app = App(token=os.environ.get("SLACK_BOT_TOKEN"))

# Oracle connection
def get_oracle_connection():
    """Connect to Oracle R12"""
    return cx_Oracle.connect(
        user=os.environ.get("ORACLE_USER"),
        password=os.environ.get("ORACLE_PASS"),
        dsn=os.environ.get("ORACLE_DSN")
    )

def get_expense_status(report_identifier):
    """
    Get expense report status from Oracle R12
    
    Args:
        report_identifier: Report number or ID
    Returns:
        dict with report details
    """
    conn = get_oracle_connection()
    cursor = conn.cursor()
    
    # Query to get expense status
    query = """
        SELECT 
            erh.report_header_id,
            erh.invoice_num,
            ppf.full_name AS employee_name,
            ppf.employee_number,
            erh.description,
            erh.total,
            erh.currency_code,
            erh.expense_status_code,
            CASE erh.expense_status_code
                WHEN 'APPROVED' THEN 'Approved'
                WHEN 'PAID' THEN 'Paid'
                WHEN 'REJECTED' THEN 'Rejected'
                WHEN 'SAVED' THEN 'Saved (Draft)'
                WHEN 'WITHDRAWN' THEN 'Withdrawn'
                WHEN 'SUBMIT' THEN 'Submitted'
                WHEN 'PENDING_MGMT_APPROVAL' THEN 'Pending Manager Approval'
                WHEN 'PENDING_PAYABLES_APPROVAL' THEN 'Pending Payables Approval'
                WHEN 'PEND_HOLD' THEN 'On Hold'
                ELSE erh.expense_status_code
            END AS status_display,
            erh.creation_date,
            erh.week_end_date,
            erh.source,
            fu_creator.user_name AS created_by_user,
            -- Get approver info
            (SELECT ppf2.full_name 
             FROM wf_item_activity_statuses wias,
                  wf_notifications wn,
                  fnd_user fu2,
                  per_all_people_f ppf2
             WHERE wias.item_type = 'APEXP'
               AND wias.item_key = TO_CHAR(erh.report_header_id)
               AND wias.notification_id = wn.notification_id
               AND wn.recipient_role = fu2.user_name
               AND fu2.employee_id = ppf2.person_id
               AND wn.status IN ('OPEN', 'MAIL')
               AND SYSDATE BETWEEN ppf2.effective_start_date AND ppf2.effective_end_date
               AND ROWNUM = 1
            ) AS current_approver,
            -- Get last action date
            (SELECT MAX(wn.begin_date)
             FROM wf_item_activity_statuses wias,
                  wf_notifications wn
             WHERE wias.item_type = 'APEXP'
               AND wias.item_key = TO_CHAR(erh.report_header_id)
               AND wias.notification_id = wn.notification_id
            ) AS last_action_date
        FROM 
            ap_expense_report_headers_all erh,
            per_all_people_f ppf,
            fnd_user fu_creator
        WHERE 
            erh.employee_id = ppf.person_id
            AND erh.created_by = fu_creator.user_id
            AND SYSDATE BETWEEN ppf.effective_start_date AND ppf.effective_end_date
            AND (
                UPPER(erh.invoice_num) = UPPER(:identifier)
                OR erh.report_header_id = :identifier
            )
        ORDER BY erh.creation_date DESC
        FETCH FIRST 1 ROWS ONLY
    """
    
    try:
        cursor.execute(query, {'identifier': report_identifier})
        row = cursor.fetchone()
        
        if row:
            result = {
                'report_id': row[0],
                'report_number': row[1],
                'employee_name': row[2],
                'employee_number': row[3],
                'description': row[4] or 'N/A',
                'total': float(row[5]) if row[5] else 0,
                'currency': row[6] or 'USD',
                'status_code': row[7],
                'status': row[8],
                'created_date': row[9].strftime('%Y-%m-%d') if row[9] else 'N/A',
                'week_ending': row[10].strftime('%Y-%m-%d') if row[10] else 'N/A',
                'source': row[11] or 'N/A',
                'created_by': row[12] or 'N/A',
                'current_approver': row[13] or 'N/A',
                'last_action': row[14].strftime('%Y-%m-%d %H:%M') if row[14] else 'N/A'
            }
            
            # Get expense lines
            lines_query = """
                SELECT 
                    erl.report_line_id,
                    erl.amount,
                    erl.justification,
                    erl.expense_type,
                    erl.start_expense_date
                FROM 
                    ap_expense_report_lines_all erl
                WHERE 
                    erl.report_header_id = :report_id
                ORDER BY erl.report_line_id
            """
            cursor.execute(lines_query, {'report_id': result['report_id']})
            lines = cursor.fetchall()
            
            result['line_count'] = len(lines)
            result['lines'] = []
            for line in lines[:5]:  # Show max 5 lines
                result['lines'].append({
                    'amount': float(line[1]) if line[1] else 0,
                    'justification': line[2] or 'N/A',
                    'type': line[3] or 'N/A',
                    'date': line[4].strftime('%Y-%m-%d') if line[4] else 'N/A'
                })
            
            cursor.close()
            conn.close()
            return result
        else:
            cursor.close()
            conn.close()
            return None
            
    except Exception as e:
        cursor.close()
        conn.close()
        raise Exception(f"Database error: {str(e)}")

def format_status_message(report_data):
    """Format expense status for Slack"""
    
    # Status emoji
    status_emoji = {
        'APPROVED': '✅',
        'PAID': '💰',
        'REJECTED': '❌',
        'SAVED': '📝',
        'SUBMIT': '📤',
        'PENDING_MGMT_APPROVAL': '⏳',
        'PENDING_PAYABLES_APPROVAL': '⏳',
        'WITHDRAWN': '🚫',
        'PEND_HOLD': '⏸️'
    }
    
    emoji = status_emoji.get(report_data['status_code'], '📄')
    
    # Format currency
    amount_formatted = f"{report_data['currency']} {report_data['total']:,.2f}"
    
    # Build message
    message = f"""
{emoji} *Expense Report Status*

━━━━━━━━━━━━━━━━━━━━━━━━━━━

*Report Number:* {report_data['report_number']}
*Status:* {report_data['status']}
*Employee:* {report_data['employee_name']} ({report_data['employee_number']})
*Total Amount:* {amount_formatted}

*Details:*
• Description: {report_data['description']}
• Created Date: {report_data['created_date']}
• Week Ending: {report_data['week_ending']}
• Source: {report_data['source']}
• Line Items: {report_data['line_count']}
"""
    
    # Add approver if pending
    if report_data['current_approver'] != 'N/A':
        message += f"\n*Current Approver:* {report_data['current_approver']}"
    
    if report_data['last_action'] != 'N/A':
        message += f"\n*Last Action:* {report_data['last_action']}"
    
    # Add line items
    if report_data['lines']:
        message += "\n\n*Recent Line Items:*"
        for i, line in enumerate(report_data['lines'], 1):
            message += f"\n  {i}. {line['type']} - {report_data['currency']} {line['amount']:,.2f} ({line['date']})"
    
    message += "\n\n━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    
    return message

# Slack command: /expense-status
@app.command("/expense-status")
def handle_expense_status(ack, command, say):
    """
    Handle /expense-status command
    Usage: /expense-status EXP-2025-001234
    """
    ack()
    
    # Get report identifier from command
    report_id = command['text'].strip()
    
    if not report_id:
        say("❌ Please provide an expense report number or ID.\nUsage: `/expense-status EXP-2025-001234`")
        return
    
    try:
        # Show loading message
        say(f"🔍 Looking up expense report: `{report_id}`...")
        
        # Query Oracle
        report_data = get_expense_status(report_id)
        
        if report_data:
            # Format and send status
            message = format_status_message(report_data)
            say(message)
        else:
            say(f"❌ Expense report not found: `{report_id}`\n\nPlease check:\n• Report number is correct\n• Report exists in the system")
    
    except Exception as e:
        say(f"❌ Error retrieving expense status: {str(e)}")
        print(f"Error: {e}")

# Start the app
if __name__ == "__main__":
    print("=" * 60)
    print("  🤖 iExpenses Status Checker Starting...")
    print("=" * 60)
    print("\n  Commands available:")
    print("    /expense-status <report_number>")
    print("\n  Bot is running - press Ctrl+C to stop")
    print("=" * 60)
    print()
    
    handler = SocketModeHandler(app, os.environ.get("SLACK_APP_TOKEN"))
    handler.start()
