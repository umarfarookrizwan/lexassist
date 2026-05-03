from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base
from sc_models import SupremeCourtCase, IngestionLog  # noqa: F401 — ensures SC tables are created
import os
from dotenv import load_dotenv

load_dotenv()

# PostgreSQL Database — enterprise-grade relational DB for LexAssist.
# Falls back to SQLite if DATABASE_URL is not set (for backwards compatibility).
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/lexassist"
)

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True  # Auto-reconnect on stale connections
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    from sqlalchemy import text
    from models import Base
    
    # 1. Ensure pgvector extension is enabled
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()
        
    # 2. Create tables
    Base.metadata.create_all(bind=engine)
    
    # 3. Repair Step: Manually ensure the 'embedding' column exists
    # (In case the table was created without it during a previous failed run)
    with engine.connect() as conn:
        try:
            # Check if column exists
            result = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='legal_act_sections' AND column_name='embedding'"))
            if not result.fetchone():
                print("🛠️ Repairing database: Adding missing 'embedding' column...")
                conn.execute(text("ALTER TABLE legal_act_sections ADD COLUMN embedding vector(384)"))
                conn.commit()
                print("✅ 'embedding' column added successfully.")
        except Exception as e:
            print(f"⚠️ Repair check skipped or failed: {e}")
            
    print("✅ Database initialized (PostgreSQL + pgvector)")

# Dependency to inject DB memory session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
