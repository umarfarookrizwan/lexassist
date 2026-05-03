"""
LexAssist Data Migration: SQLite → PostgreSQL
Transfers all existing data from lexassist.db into the new PostgreSQL database.
Run once after setting up PostgreSQL: python migrate_to_postgres.py
"""
import sqlite3
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

load_dotenv()

# ── Source: SQLite ──
SQLITE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lexassist.db")

# ── Target: PostgreSQL ──
PG_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/lexassist")

def migrate():
    if not os.path.exists(SQLITE_PATH):
        print("❌ No lexassist.db found. Nothing to migrate.")
        return

    print(f"📂 Source: {SQLITE_PATH}")
    print(f"🐘 Target: {PG_URL.split('@')[1] if '@' in PG_URL else PG_URL}")
    print()

    # Connect to SQLite
    sqlite_conn = sqlite3.connect(SQLITE_PATH)
    sqlite_conn.row_factory = sqlite3.Row
    sqlite_cur = sqlite_conn.cursor()

    # Connect to PostgreSQL via SQLAlchemy
    pg_engine = create_engine(PG_URL, pool_pre_ping=True)

    # Create all tables in PostgreSQL first
    from models import Base
    from sc_models import SupremeCourtCase, IngestionLog  # noqa: F401
    Base.metadata.create_all(bind=pg_engine)
    print("✅ PostgreSQL tables created successfully.")

    PgSession = sessionmaker(bind=pg_engine)
    pg_session = PgSession()

    # ── Table migration order (respecting foreign keys) ──
    tables = [
        "users",
        "chat_sessions",
        "chat_messages",
        "query_logs",
        "supreme_court_cases",
        "ingestion_logs",
    ]

    for table_name in tables:
        try:
            # Check if table exists in SQLite
            sqlite_cur.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'")
            if not sqlite_cur.fetchone():
                print(f"⏭️  Table '{table_name}' not found in SQLite — skipping.")
                continue

            # Read all rows from SQLite
            sqlite_cur.execute(f"SELECT * FROM {table_name}")
            rows = sqlite_cur.fetchall()

            if not rows:
                print(f"⏭️  Table '{table_name}' is empty — skipping.")
                continue

            # Get column names
            columns = [desc[0] for desc in sqlite_cur.description]

            # Clear existing data in PostgreSQL table (in case of re-run)
            pg_session.execute(text(f"DELETE FROM {table_name}"))
            pg_session.commit()

            # Insert rows into PostgreSQL
            inserted = 0
            for row in rows:
                values = dict(zip(columns, row))
                # Build INSERT statement
                col_names = ", ".join(columns)
                placeholders = ", ".join([f":{col}" for col in columns])
                insert_sql = text(f"INSERT INTO {table_name} ({col_names}) VALUES ({placeholders})")
                
                try:
                    pg_session.execute(insert_sql, values)
                    inserted += 1
                except Exception as e:
                    print(f"  ⚠️ Skipped row in '{table_name}': {e}")
                    pg_session.rollback()
                    continue

            pg_session.commit()

            # Reset PostgreSQL sequence to continue after max ID
            try:
                max_id = max(row['id'] for row in rows) if rows else 0
                pg_session.execute(text(f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), {max_id}, true)"))
                pg_session.commit()
            except Exception:
                pass  # Some tables might not have auto-increment sequences

            print(f"✅ Migrated '{table_name}': {inserted}/{len(rows)} rows")

        except Exception as e:
            print(f"❌ Error migrating '{table_name}': {e}")
            pg_session.rollback()

    # Final stats
    print()
    print("=" * 50)
    print("🎉 Migration complete!")
    print()
    for table_name in tables:
        try:
            result = pg_session.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            count = result.scalar()
            print(f"   📊 {table_name}: {count} rows")
        except Exception:
            print(f"   📊 {table_name}: (table not found)")
    print("=" * 50)

    pg_session.close()
    sqlite_conn.close()

if __name__ == "__main__":
    migrate()
