"""
LexAssist Database Migration v2
Adds the 'category' column to the existing 'legal_act_sections' table
and populates it based on the 12-category system without deleting any data.
"""
import os
import sys
from sqlalchemy import text

# Ensure backend imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, engine

# The 12-category mapping
CATEGORY_MAP = {
    # 1. Criminal Laws
    "BNS": "1. Criminal Laws", "BNSS": "1. Criminal Laws", "BSA": "1. Criminal Laws",
    "IPC": "1. Criminal Laws", "CRPC": "1. Criminal Laws", "EVIDENCE": "1. Criminal Laws",
    "NDPS": "1. Criminal Laws", "UAPA": "1. Criminal Laws", "PMLA": "1. Criminal Laws",
    "CORRUPTION": "1. Criminal Laws", "JUVENILE_JUSTICE": "1. Criminal Laws",
    "POCSO": "1. Criminal Laws", "DOMESTIC_VIOLENCE": "1. Criminal Laws",
    "DOWRY": "1. Criminal Laws", "SATI": "1. Criminal Laws",
    "IMMORAL_TRAFFIC": "1. Criminal Laws", "INDECENT_REPRESENTATION": "1. Criminal Laws",
    "SC_ST_ATROCITIES": "1. Criminal Laws", "ARMS": "1. Criminal Laws",
    "EXPLOSIVE_SUBSTANCES": "1. Criminal Laws", "EXPLOSIVES": "1. Criminal Laws",
    "OFFICIAL_SECRETS": "1. Criminal Laws", "NATIONAL_SECURITY": "1. Criminal Laws",
    "PREVENTIVE_DETENTION": "1. Criminal Laws", "CRIMINAL_LAW_AMENDMENT": "1. Criminal Laws",
    "IDENTIFICATION_PRISONERS": "1. Criminal Laws", "PRISONS": "1. Criminal Laws",
    "PRISONERS": "1. Criminal Laws", "HABITUAL_OFFENDERS": "1. Criminal Laws",
    "PROBATION": "1. Criminal Laws", "EXTRADITION": "1. Criminal Laws",
    "FUGITIVE_OFFENDERS": "1. Criminal Laws", "UAPA_TRIBUNAL": "1. Criminal Laws",
    "CRIMINAL_IDENTIFICATION": "1. Criminal Laws",

    # 2. Civil Laws
    "CONTRACT": "2. Civil Laws", "TPA": "2. Civil Laws", "SRA": "2. Civil Laws",
    "LIMITATION": "2. Civil Laws", "EASEMENTS": "2. Civil Laws", "CPC": "2. Civil Laws",
    "INDIAN_SUCCESSION": "2. Civil Laws", "TRUSTS": "2. Civil Laws", "PARTITION": "2. Civil Laws",
    "PUBLIC_PREMISES": "2. Civil Laws", "SUITS_VALUATION": "2. Civil Laws",
    "COURT_FEES": "2. Civil Laws", "CIVIL_COURTS": "2. Civil Laws", "GUARDIAN_WARDS": "2. Civil Laws",
    "FATAL_ACCIDENTS": "2. Civil Laws", "LEGAL_REPRESENTATIVES": "2. Civil Laws",
    "CPC_AMENDMENT": "2. Civil Laws", "INTEREST": "2. Civil Laws", "BENAMI": "2. Civil Laws",
    "RECOVERY_DEBTS": "2. Civil Laws",

    # 3. Constitutional & Administrative Laws
    "CONSTITUTION": "3. Constitutional & Administrative Laws",
    "ADMIN_TRIBUNALS": "3. Constitutional & Administrative Laws",
    "RPA": "3. Constitutional & Administrative Laws",
    "DELIMITATION": "3. Constitutional & Administrative Laws",

    # 4. Corporate & Business Laws
    "COMPANIES": "4. Corporate & Business Laws", "LLP": "4. Corporate & Business Laws",
    "PARTNERSHIP": "4. Corporate & Business Laws", "COMPETITION": "4. Corporate & Business Laws",
    "IBC": "4. Corporate & Business Laws",

    # 5. Labour & Employment Laws
    "INDUSTRIAL_DISPUTES": "5. Labour & Employment Laws", "MINIMUM_WAGES": "5. Labour & Employment Laws",
    "PAYMENT_WAGES": "5. Labour & Employment Laws", "EPF": "5. Labour & Employment Laws",
    "FACTORIES": "5. Labour & Employment Laws",

    # 6. Family Laws
    "HINDU_MARRIAGE": "6. Family Laws", "HINDU_SUCCESSION": "6. Family Laws",
    "SPECIAL_MARRIAGE": "6. Family Laws", "MUSLIM_PERSONAL_LAW": "6. Family Laws",
    "DIVORCE": "6. Family Laws",

    # 7. Property & Land Laws
    "REGISTRATION": "7. Property & Land Laws", "STAMP": "7. Property & Land Laws",
    "LAND_ACQUISITION": "7. Property & Land Laws", "RERA": "7. Property & Land Laws",

    # 8. Banking & Finance Laws
    "RBI": "8. Banking & Finance Laws", "BANKING_REGULATION": "8. Banking & Finance Laws",
    "NI": "8. Banking & Finance Laws", "SARFAESI": "8. Banking & Finance Laws",

    # 9. Cyber & Technology Laws
    "IT": "9. Cyber & Technology Laws", "DPDP": "9. Cyber & Technology Laws",
    "TRAI": "9. Cyber & Technology Laws",

    # 10. Consumer & Public Laws
    "CONSUMER_PROTECTION": "10. Consumer & Public Laws", "RTI": "10. Consumer & Public Laws",
    "LEGAL_SERVICES": "10. Consumer & Public Laws",

    # 11. Environmental Laws
    "ENVIRONMENT": "11. Environmental Laws", "AIR": "11. Environmental Laws",
    "WATER": "11. Environmental Laws", "WILDLIFE": "11. Environmental Laws",

    # 12. Motor & Transport Laws
    "MOTOR_VEHICLES": "12. Motor & Transport Laws", "RAILWAYS": "12. Motor & Transport Laws",
    "CARRIAGE_BY_AIR": "12. Motor & Transport Laws",
}

def migrate():
    print("🚀 Running Database Migration...")
    db = SessionLocal()
    
    try:
        # 1. Add the column using raw SQL (ignore error if column exists)
        print("🛠️ Adding 'category' column to 'legal_act_sections'...")
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE legal_act_sections ADD COLUMN IF NOT EXISTS category VARCHAR;"))
            conn.commit()
        print("✅ Column ensured.")

        # 2. Update rows in batches based on mapping
        print("📈 Populating categories for existing rows...")
        total_updated = 0
        for act_short, category in CATEGORY_MAP.items():
            result = db.execute(
                text("UPDATE legal_act_sections SET category = :category WHERE act_short = :act_short AND (category IS NULL OR category = '')"),
                {"category": category, "act_short": act_short}
            )
            total_updated += result.rowcount
            db.commit()
        
        # 3. Handle any leftovers as 'Other_Acts'
        result = db.execute(text("UPDATE legal_act_sections SET category = 'Other_Acts' WHERE category IS NULL OR category = ''"))
        total_updated += result.rowcount
        db.commit()

        print(f"🎉 Migration Complete! {total_updated} rows updated with categories.")
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    migrate()
