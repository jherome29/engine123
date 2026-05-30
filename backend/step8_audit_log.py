import sqlite3
import json

def log_action(user_or_operator, action_done, affected_record, old_value=None, new_value=None):
    """
    Writes a row to the audit_log table.
    """
    conn = sqlite3.connect('pokeday2.db')
    cursor = conn.cursor()
    
    old_val_str = json.dumps(old_value) if old_value else None
    new_val_str = json.dumps(new_value) if new_value else None
    
    cursor.execute('''
        INSERT INTO audit_log 
        (user_or_operator, action_done, affected_record, old_value, new_value)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_or_operator, action_done, affected_record, old_val_str, new_val_str))
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    # Simple test for QA Check 8
    print("Testing Audit Log...")
    log_action("System", "Test Audit", "audit_log", None, {"status": "ok"})
    
    conn = sqlite3.connect('pokeday2.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT 1")
    print(cursor.fetchone())
    conn.close()
