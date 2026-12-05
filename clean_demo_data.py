import sqlite3
import os
from datetime import datetime, timedelta

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

def table_exists(cursor, table_name):
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
    return cursor.fetchone() is not None

def column_exists(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    return any(row[1] == column_name for row in cursor.fetchall())

def clean_database(db_filename):
    db_path = os.path.join(ROOT_DIR, db_filename)
    if not os.path.exists(db_path):
        print(f"Skipping {db_filename} (does not exist)")
        return

    print(f"Purging demo data from {db_filename}...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    demo_tables = [
        "orders", "customers", "dispute_logs", "promoted_products",
        "recommendation_email_logs", "recommendation_click_logs",
        "auto_calls", "admin_sessions", "payment_transactions"
    ]
    for table in demo_tables:
        if table_exists(cursor, table):
            cursor.execute(f"DELETE FROM {table}")
            print(f"  [CLEARED] {table}")

    if table_exists(cursor, "trial_grants"):
        cursor.execute(
            "DELETE FROM trial_grants WHERE normalized_email LIKE 'merchant_%' OR normalized_email LIKE 'storeowner%' OR normalized_email LIKE '%@test%'"
        )
        print("  [CLEANED] trial_grants (test emails)")

    if table_exists(cursor, "merchant_config"):
        cursor.execute("UPDATE merchant_config SET store_name = 'My E-Commerce Store', currency = 'PKR'")
        if column_exists(cursor, "merchant_config", "store_platform"):
            cursor.execute("UPDATE merchant_config SET store_platform = 'CUSTOM', default_courier = 'POSTEX'")
        if column_exists(cursor, "merchant_config", "easypaisa_number"):
            cursor.execute("UPDATE merchant_config SET easypaisa_number = '03324939203', trial_fee_pkr = 0, trial_duration_days = 7")
        if column_exists(cursor, "merchant_config", "auto_calls_enabled"):
            cursor.execute("UPDATE merchant_config SET auto_calls_enabled = 0")

    if table_exists(cursor, "admin_users"):
        # Purge temporary test merchant registrations
        cursor.execute("DELETE FROM admin_users WHERE email LIKE 'merchant_%' OR email LIKE 'storeowner%' OR email LIKE '%@test%'")
        now = datetime.utcnow()
        trial_ends = now + timedelta(days=7)
        cursor.execute("SELECT id FROM admin_users")
        users = cursor.fetchall()
        for u in users:
            uid = u[0]
            if column_exists(cursor, "admin_users", "subscription_plan"):
                cursor.execute("""
                    UPDATE admin_users SET
                        store_name = 'My E-Commerce Store',
                        subscription_plan = '7-Day Trial',
                        subscription_billing = '7_DAYS',
                        subscription_price_pkr = 0,
                        subscription_status = 'ACTIVE',
                        orders_limit = 500
                    WHERE id = ?
                """, (uid,))
            if column_exists(cursor, "admin_users", "trial_starts_at"):
                cursor.execute("""
                    UPDATE admin_users SET
                        trial_starts_at = ?,
                        trial_ends_at = ?,
                        payment_method = 'FREE_TRIAL',
                        payment_account = '',
                        payment_trx_id = '',
                        payment_amount_pkr = 0.0,
                        payment_verified = 1
                    WHERE id = ?
                """, (now.strftime("%Y-%m-%d %H:%M:%S"), trial_ends.strftime("%Y-%m-%d %H:%M:%S"), uid))

    conn.commit()
    conn.close()
    print(f"Successfully purged all demo data from {db_filename}!\n")

if __name__ == "__main__":
    clean_database("zentro.db")
    clean_database("swiftcod.db")
