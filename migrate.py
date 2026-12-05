import sqlite3
from app.database import engine, Base, DB_PATH, is_sqlite

def add_columns_if_missing(cursor, table, col_defs):
    cursor.execute(f"PRAGMA table_info({table})")
    existing_cols = [row[1] for row in cursor.fetchall()]
    if not existing_cols:
        return
    for col_name, col_type in col_defs.items():
        if col_name not in existing_cols:
            print(f"Adding {col_name} ({col_type}) to {table}...")
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}")

def recreate_customers_if_global_unique(cursor):
    indexes = cursor.execute("SELECT name, sql FROM sqlite_master WHERE type='index' AND tbl_name='customers'").fetchall()
    has_old_global_unique = any("phone_number" in (sql or "") and "merchant_id" not in (sql or "") and "UNIQUE" in (sql or "").upper() for _, sql in indexes)
    # Also check table SQL for inline UNIQUE on phone_number
    tbl_sql_row = cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='customers'").fetchone()
    tbl_sql = (tbl_sql_row[0] if tbl_sql_row else "") or ""
    if "uq_customer_merchant_phone" in tbl_sql:
        return
    if not has_old_global_unique and "ix_customers_phone_number" not in str(indexes):
        return
    # Check if ix_customers_phone_number was created UNIQUE
    is_unique_ix = cursor.execute("PRAGMA index_list('customers')").fetchall()
    needs_rebuild = False
    for row in is_unique_ix:
        # row = (seq, name, unique, origin, partial)
        if row[2] == 1:
            cols = [c[2] for c in cursor.execute(f"PRAGMA index_info('{row[1]}')").fetchall()]
            if cols == ["phone_number"]:
                needs_rebuild = True
    if not needs_rebuild:
        return

    print("Upgrading customers table for multi-tenant (merchant_id, phone_number) uniqueness...")
    cursor.execute("PRAGMA foreign_keys=OFF")
    cursor.execute("""
        CREATE TABLE customers_new (
            id INTEGER PRIMARY KEY,
            merchant_id INTEGER REFERENCES merchant_config(id),
            phone_number VARCHAR(50),
            full_name VARCHAR(100) DEFAULT '',
            email VARCHAR(150),
            total_orders INTEGER DEFAULT 0,
            delivered_orders INTEGER DEFAULT 0,
            returned_orders INTEGER DEFAULT 0,
            risk_level VARCHAR(50) DEFAULT 'LOW',
            interest_tags VARCHAR(255) DEFAULT '',
            is_unsubscribed_from_marketing INTEGER DEFAULT 0,
            unsubscribe_token VARCHAR(100) UNIQUE,
            unsubscribed_at DATETIME,
            is_unsubscribed_from_whatsapp BOOLEAN DEFAULT 0,
            whatsapp_unsubscribed_at DATETIME,
            created_at DATETIME,
            CONSTRAINT uq_customer_merchant_phone UNIQUE (merchant_id, phone_number)
        )
    """)
    cursor.execute("""
        INSERT INTO customers_new (
            id, merchant_id, phone_number, full_name, email, total_orders,
            delivered_orders, returned_orders, risk_level, interest_tags,
            is_unsubscribed_from_marketing, unsubscribe_token, unsubscribed_at,
            is_unsubscribed_from_whatsapp, whatsapp_unsubscribed_at, created_at
        )
        SELECT id, merchant_id, phone_number, full_name, email, total_orders,
               delivered_orders, returned_orders, risk_level, interest_tags,
               is_unsubscribed_from_marketing, unsubscribe_token, unsubscribed_at,
               COALESCE(is_unsubscribed_from_whatsapp, 0), whatsapp_unsubscribed_at, created_at
        FROM customers
    """)
    cursor.execute("DROP TABLE customers")
    cursor.execute("ALTER TABLE customers_new RENAME TO customers")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_customers_id ON customers (id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_customers_merchant_id ON customers (merchant_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_customers_phone_number ON customers (phone_number)")
    cursor.execute("PRAGMA foreign_keys=ON")

def recreate_orders_if_global_unique(cursor):
    tbl_sql_row = cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='orders'").fetchone()
    tbl_sql = (tbl_sql_row[0] if tbl_sql_row else "") or ""
    if "uq_order_merchant_number" in tbl_sql:
        return
    is_unique_ix = cursor.execute("PRAGMA index_list('orders')").fetchall()
    needs_rebuild = False
    for row in is_unique_ix:
        if row[2] == 1:
            cols = [c[2] for c in cursor.execute(f"PRAGMA index_info('{row[1]}')").fetchall()]
            if cols == ["order_number"]:
                needs_rebuild = True
    if not needs_rebuild:
        return

    print("Upgrading orders table for multi-tenant (merchant_id, order_number) uniqueness...")
    cursor.execute("PRAGMA foreign_keys=OFF")
    cursor.execute("""
        CREATE TABLE orders_new (
            id INTEGER PRIMARY KEY,
            merchant_id INTEGER REFERENCES merchant_config(id),
            order_number VARCHAR(50),
            customer_id INTEGER REFERENCES customers(id),
            customer_name VARCHAR(100),
            customer_phone VARCHAR(50),
            customer_email VARCHAR(150),
            delivery_city VARCHAR(100),
            shipping_address TEXT,
            address_status VARCHAR(50) DEFAULT 'COMPLETE',
            items_summary TEXT,
            total_amount FLOAT DEFAULT 0.0,
            currency VARCHAR(10) DEFAULT 'PKR',
            payment_method VARCHAR(50) DEFAULT 'COD',
            status VARCHAR(50) DEFAULT 'PENDING_CONFIRMATION',
            risk_score VARCHAR(50) DEFAULT 'LOW',
            is_duplicate BOOLEAN DEFAULT 0,
            risk_override_approved BOOLEAN DEFAULT 0,
            stats_counted_outcome VARCHAR(30),
            source_platform VARCHAR(50) DEFAULT 'CUSTOM',
            assigned_courier VARCHAR(50) DEFAULT 'POSTEX',
            courier_tracking_code VARCHAR(100),
            courier_order_code VARCHAR(100),
            awb_url VARCHAR(500),
            postex_tracking_code VARCHAR(100),
            postex_order_code VARCHAR(100),
            confirmation_method VARCHAR(50) DEFAULT 'MANUAL',
            call_status VARCHAR(50),
            call_notes TEXT,
            call_attempted_at DATETIME,
            last_rider_remark VARCHAR(200),
            order_notes TEXT,
            created_at DATETIME,
            updated_at DATETIME,
            CONSTRAINT uq_order_merchant_number UNIQUE (merchant_id, order_number)
        )
    """)
    cursor.execute("""
        INSERT INTO orders_new (
            id, merchant_id, order_number, customer_id, customer_name, customer_phone,
            customer_email, delivery_city, shipping_address, address_status, items_summary,
            total_amount, currency, payment_method, status, risk_score, is_duplicate,
            risk_override_approved, stats_counted_outcome, source_platform, assigned_courier,
            courier_tracking_code, courier_order_code, awb_url, postex_tracking_code,
            postex_order_code, confirmation_method, call_status, call_notes,
            call_attempted_at, last_rider_remark, order_notes, created_at, updated_at
        )
        SELECT id, merchant_id, order_number, customer_id, customer_name, customer_phone,
               customer_email, delivery_city, shipping_address, COALESCE(address_status, 'COMPLETE'),
               items_summary, total_amount, currency, payment_method, status, risk_score,
               COALESCE(is_duplicate, 0), COALESCE(risk_override_approved, 0), stats_counted_outcome,
               source_platform, assigned_courier, courier_tracking_code, courier_order_code,
               awb_url, postex_tracking_code, postex_order_code, confirmation_method,
               call_status, call_notes, call_attempted_at, last_rider_remark,
               order_notes, created_at, updated_at
        FROM orders
    """)
    cursor.execute("DROP TABLE orders")
    cursor.execute("ALTER TABLE orders_new RENAME TO orders")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_orders_id ON orders (id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_orders_merchant_id ON orders (merchant_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_orders_order_number ON orders (order_number)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_orders_customer_phone ON orders (customer_phone)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_orders_status ON orders (status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_orders_courier_tracking_code ON orders (courier_tracking_code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_orders_postex_tracking_code ON orders (postex_tracking_code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_orders_created_at ON orders (created_at)")
    cursor.execute("PRAGMA foreign_keys=ON")

def migrate():
    # Create any brand-new tables first
    Base.metadata.create_all(bind=engine)

    if not is_sqlite:
        print("Non-SQLite database configured; Base.metadata.create_all executed.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Update merchant_config
    merchant_cols = {
        "owner_user_id": "INTEGER",
        "store_platform": "VARCHAR(50) DEFAULT 'CUSTOM'",
        "store_api_key_hash": "VARCHAR(128)",
        "store_api_key_prefix": "VARCHAR(32) DEFAULT ''",
        "store_website_url": "VARCHAR(255) DEFAULT ''",
        "store_phone": "VARCHAR(50) DEFAULT '03324939203'",
        "pickup_address": "TEXT DEFAULT 'Main Warehouse, Lahore, Pakistan'",
        "easypaisa_number": "VARCHAR(50) DEFAULT '03324939203'",
        "easypaisa_account_title": "VARCHAR(100) DEFAULT 'Store Operations & Dispatch'",
        "trial_fee_pkr": "INTEGER DEFAULT 0",
        "trial_duration_days": "INTEGER DEFAULT 7",
        "auto_calls_enabled": "BOOLEAN DEFAULT 0",
        "woocommerce_url": "VARCHAR(255) DEFAULT ''",
        "woocommerce_consumer_key": "VARCHAR(200) DEFAULT ''",
        "woocommerce_consumer_secret": "TEXT DEFAULT ''",
        "woocommerce_webhook_secret": "TEXT DEFAULT ''",
        "default_courier": "VARCHAR(50) DEFAULT 'POSTEX'",
        "leopards_api_key": "VARCHAR(200) DEFAULT ''",
        "leopards_api_password": "TEXT DEFAULT ''",
        "leopards_client_id": "VARCHAR(100) DEFAULT ''",
        "trax_api_key": "TEXT DEFAULT ''",
        "trax_pickup_address_id": "VARCHAR(100) DEFAULT ''",
        "whatsapp_verify_token": "VARCHAR(200) DEFAULT ''",
        "smtp_host": "VARCHAR(100) DEFAULT 'smtp.gmail.com'",
        "smtp_port": "INTEGER DEFAULT 587",
        "smtp_user": "VARCHAR(100) DEFAULT ''",
        "smtp_password": "TEXT DEFAULT ''",
        "sender_email": "VARCHAR(100) DEFAULT 'orders@swiftcod.pk'",
        "sender_name": "VARCHAR(100) DEFAULT 'My Store'",
        "hold_high_risk_orders": "BOOLEAN DEFAULT 1",
        "merchant_excluded_categories": "VARCHAR(500) DEFAULT ''",
    }
    add_columns_if_missing(cursor, "merchant_config", merchant_cols)

    # 2. Update customers
    customer_cols = {
        "merchant_id": "INTEGER",
        "email": "VARCHAR(150)",
        "interest_tags": "VARCHAR(255) DEFAULT ''",
        "is_unsubscribed_from_marketing": "INTEGER DEFAULT 0",
        "unsubscribe_token": "VARCHAR(100)",
        "unsubscribed_at": "DATETIME",
        "is_unsubscribed_from_whatsapp": "BOOLEAN DEFAULT 0",
        "whatsapp_unsubscribed_at": "DATETIME",
    }
    add_columns_if_missing(cursor, "customers", customer_cols)
    recreate_customers_if_global_unique(cursor)

    # 3. Update orders
    order_cols = {
        "merchant_id": "INTEGER",
        "customer_email": "VARCHAR(150)",
        "address_status": "VARCHAR(50) DEFAULT 'COMPLETE'",
        "is_duplicate": "BOOLEAN DEFAULT 0",
        "risk_override_approved": "BOOLEAN DEFAULT 0",
        "stats_counted_outcome": "VARCHAR(30)",
        "source_platform": "VARCHAR(50) DEFAULT 'CUSTOM'",
        "assigned_courier": "VARCHAR(50) DEFAULT 'POSTEX'",
        "courier_tracking_code": "VARCHAR(100)",
        "courier_order_code": "VARCHAR(100)",
        "confirmation_method": "VARCHAR(50) DEFAULT 'MANUAL'",
        "call_status": "VARCHAR(50)",
        "call_notes": "TEXT",
        "call_attempted_at": "DATETIME",
        "payment_method": "VARCHAR(50) DEFAULT 'COD'",
        "order_notes": "TEXT",
    }
    add_columns_if_missing(cursor, "orders", order_cols)
    recreate_orders_if_global_unique(cursor)

    # 4. Update dispute_logs, promoted_products, recommendation_email_logs
    add_columns_if_missing(cursor, "dispute_logs", {"merchant_id": "INTEGER"})
    add_columns_if_missing(cursor, "promoted_products", {
        "merchant_id": "INTEGER",
        "daily_budget_pkr": "FLOAT DEFAULT 0.0",
        "total_budget_pkr": "FLOAT DEFAULT 0.0",
        "spent_today_pkr": "FLOAT DEFAULT 0.0",
        "spent_total_pkr": "FLOAT DEFAULT 0.0",
        "last_spend_reset_date": "VARCHAR(20)",
    })
    add_columns_if_missing(cursor, "recommendation_email_logs", {"merchant_id": "INTEGER"})

    # 5. Update admin_users & admin_sessions & payment_transactions
    admin_cols = {
        "merchant_id": "INTEGER",
        "trial_starts_at": "DATETIME",
        "trial_ends_at": "DATETIME",
        "payment_method": "VARCHAR(50) DEFAULT 'EASYPAISA'",
        "payment_account": "VARCHAR(50) DEFAULT '03324939203'",
        "payment_trx_id": "VARCHAR(100)",
        "payment_amount_pkr": "FLOAT DEFAULT 50.0",
        "payment_verified": "BOOLEAN DEFAULT 0",
        "is_super_admin": "BOOLEAN DEFAULT 0",
    }
    add_columns_if_missing(cursor, "admin_users", admin_cols)
    add_columns_if_missing(cursor, "admin_sessions", {"csrf_token": "VARCHAR(128)"})
    add_columns_if_missing(cursor, "payment_transactions", {
        "merchant_id": "INTEGER",
        "reviewed_by_user_id": "INTEGER",
        "reviewed_at": "DATETIME",
        "rejection_reason": "TEXT",
    })

    conn.commit()
    conn.close()

    # Backfill trial_grants from existing AdminUser records idempotently
    from sqlalchemy.orm import Session
    from sqlalchemy.exc import IntegrityError
    from app.models import AdminUser, TrialGrant
    from app.services.auth_service import normalize_email_for_trial

    with Session(engine) as db:
        existing_admins = db.query(AdminUser).all()
        for adm in existing_admins:
            norm = normalize_email_for_trial(adm.email)
            exists = db.query(TrialGrant).filter(TrialGrant.normalized_email == norm).first()
            if not exists:
                grant = TrialGrant(
                    normalized_email=norm,
                    raw_email=adm.email,
                    admin_user_id=adm.id,
                    merchant_id=adm.merchant_id,
                    granted_at=adm.trial_starts_at or adm.created_at,
                    expires_at=adm.trial_ends_at,
                )
                try:
                    with db.begin_nested():
                        db.add(grant)
                        db.flush()
                except IntegrityError:
                    pass
        db.commit()

    print("Database migration completed successfully!")

if __name__ == "__main__":
    migrate()
