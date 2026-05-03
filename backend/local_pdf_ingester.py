"""
LexAssist — PDF → PostgreSQL Direct Ingester
Extracts sections from legal PDFs and inserts directly into PostgreSQL.
NO local .txt files are created. PostgreSQL is the single source of truth.
"""

import os
import re
import sys
import shutil

try:
    import fitz  # PyMuPDF
except ImportError:
    print("❌ PyMuPDF is not installed. Please run: pip install pymupdf")
    sys.exit(1)

# Ensure backend imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, init_db
from models import LegalActSection

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_PDF_DIR = os.path.join(BASE_DIR, "data", "Raw_PDFs")
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "Processed_PDFs")

# ═══════════════════════════════════════════════════════════════════
# Full Act Name Mapping (used for act_name column in PostgreSQL)
# ═══════════════════════════════════════════════════════════════════
ACT_NAMES = {
    # 1. Criminal Laws (Core)
    "BNS": "Bharatiya Nyaya Sanhita, 2023",
    "BNSS": "Bharatiya Nagarik Suraksha Sanhita, 2023",
    "BSA": "Bharatiya Sakshya Adhiniyam, 2023",
    "IPC": "Indian Penal Code, 1860",
    "CRPC": "Code of Criminal Procedure, 1973",
    "EVIDENCE": "Indian Evidence Act, 1872",
    "NDPS": "Narcotic Drugs and Psychotropic Substances Act, 1985",
    "UAPA": "Unlawful Activities (Prevention) Act, 1967",
    "PMLA": "Prevention of Money Laundering Act, 2002",
    # 1. Criminal Laws (Specialized)
    "CORRUPTION": "Prevention of Corruption Act, 1988",
    "JUVENILE_JUSTICE": "Juvenile Justice (Care and Protection of Children) Act, 2015",
    "POCSO": "Protection of Children from Sexual Offences Act, 2012",
    "DOMESTIC_VIOLENCE": "Protection of Women from Domestic Violence Act, 2005",
    "DOWRY": "Dowry Prohibition Act, 1961",
    "SATI": "Commission of Sati (Prevention) Act, 1987",
    "IMMORAL_TRAFFIC": "Immoral Traffic (Prevention) Act, 1956",
    "INDECENT_REPRESENTATION": "Indecent Representation of Women (Prohibition) Act, 1986",
    "SC_ST_ATROCITIES": "Scheduled Castes and Scheduled Tribes (Prevention of Atrocities) Act, 1989",
    "ARMS": "Arms Act, 1959",
    "EXPLOSIVE_SUBSTANCES": "Explosive Substances Act, 1908",
    "EXPLOSIVES": "Explosives Act, 1884",
    "OFFICIAL_SECRETS": "Official Secrets Act, 1923",
    "NATIONAL_SECURITY": "National Security Act, 1980",
    "PREVENTIVE_DETENTION": "Preventive Detention Act, 1950",
    "CRIMINAL_LAW_AMENDMENT": "Criminal Law Amendment Act, 1961",
    "IDENTIFICATION_PRISONERS": "Identification of Prisoners Act, 1920",
    "PRISONS": "Prisons Act, 1894",
    "PRISONERS": "Prisoners Act, 1900",
    "HABITUAL_OFFENDERS": "Habitual Offenders Act, 1952",
    "PROBATION": "Probation of Offenders Act, 1958",
    "EXTRADITION": "Extradition Act, 1962",
    "FUGITIVE_OFFENDERS": "Fugitive Economic Offenders Act, 2018",
    "UAPA_TRIBUNAL": "Unlawful Activities (Prevention) Tribunal Act, 1967",
    "CRIMINAL_IDENTIFICATION": "Criminal Procedure (Identification) Act, 2022",
    # 2. Civil Laws
    "CONTRACT": "Indian Contract Act, 1872",
    "TPA": "Transfer of Property Act, 1882",
    "SRA": "Specific Relief Act, 1963",
    "LIMITATION": "Limitation Act, 1963",
    "EASEMENTS": "Indian Easements Act, 1882",
    "CPC": "Code of Civil Procedure, 1908",
    "INDIAN_SUCCESSION": "Indian Succession Act, 1925",
    "TRUSTS": "Indian Trusts Act, 1882",
    "PARTITION": "Partition Act, 1893",
    "PUBLIC_PREMISES": "Public Premises (Eviction of Unauthorised Occupants) Act, 1971",
    "SUITS_VALUATION": "Suits Valuation Act, 1887",
    "COURT_FEES": "Court Fees Act, 1870",
    "CIVIL_COURTS": "Civil Courts Act, 1887",
    "GUARDIAN_WARDS": "Guardian and Wards Act, 1890",
    "FATAL_ACCIDENTS": "Fatal Accidents Act, 1855",
    "LEGAL_REPRESENTATIVES": "Legal Representatives Suits Act, 1855",
    "CPC_AMENDMENT": "Civil Procedure Code (Amendment) Act, 1999",
    "INTEREST": "Interest Act, 1978",
    "BENAMI": "Benami Transactions (Prohibition) Act, 1988",
    "RECOVERY_DEBTS": "Recovery of Debts and Bankruptcy Act, 1993",
    # 3. Constitutional & Administrative Laws
    "CONSTITUTION": "Constitution of India, 1950",
    "ADMIN_TRIBUNALS": "Administrative Tribunals Act, 1985",
    "RPA": "Representation of the People Act, 1950",
    "DELIMITATION": "Delimitation Act, 2002",
    # 4. Corporate & Business Laws
    "COMPANIES": "Companies Act, 2013",
    "LLP": "Limited Liability Partnership Act, 2008",
    "PARTNERSHIP": "Indian Partnership Act, 1932",
    "COMPETITION": "Competition Act, 2002",
    "IBC": "Insolvency and Bankruptcy Code, 2016",
    # 5. Labour & Employment Laws
    "INDUSTRIAL_DISPUTES": "Industrial Disputes Act, 1947",
    "MINIMUM_WAGES": "Minimum Wages Act, 1948",
    "PAYMENT_WAGES": "Payment of Wages Act, 1936",
    "EPF": "Employees' Provident Funds Act, 1952",
    "FACTORIES": "Factories Act, 1948",
    # 6. Family Laws
    "HINDU_MARRIAGE": "Hindu Marriage Act, 1955",
    "HINDU_SUCCESSION": "Hindu Succession Act, 1956",
    "SPECIAL_MARRIAGE": "Special Marriage Act, 1954",
    "MUSLIM_PERSONAL_LAW": "Muslim Personal Law (Shariat) Application Act, 1937",
    "DIVORCE": "Divorce Act, 1869",
    # 7. Property & Land Laws
    "REGISTRATION": "Registration Act, 1908",
    "STAMP": "Indian Stamp Act, 1899",
    "LAND_ACQUISITION": "Right to Fair Compensation and Transparency in Land Acquisition Act, 2013",
    "RERA": "Real Estate (Regulation and Development) Act, 2016",
    # 8. Banking & Finance Laws
    "RBI": "Reserve Bank of India Act, 1934",
    "BANKING_REGULATION": "Banking Regulation Act, 1949",
    "NI": "Negotiable Instruments Act, 1881",
    "SARFAESI": "SARFAESI Act, 2002",
    # 9. Cyber & Technology Laws
    "IT": "Information Technology Act, 2000",
    "DPDP": "Digital Personal Data Protection Act, 2023",
    "TRAI": "Telecom Regulatory Authority of India Act, 1997",
    # 10. Consumer & Public Laws
    "CONSUMER_PROTECTION": "Consumer Protection Act, 2019",
    "RTI": "Right to Information Act, 2005",
    "LEGAL_SERVICES": "Legal Services Authorities Act, 1987",
    # 11. Environmental Laws
    "ENVIRONMENT": "Environment (Protection) Act, 1986",
    "AIR": "Air (Prevention and Control of Pollution) Act, 1981",
    "WATER": "Water (Prevention and Control of Pollution) Act, 1974",
    "WILDLIFE": "Wild Life (Protection) Act, 1972",
    # 12. Motor & Transport Laws
    "MOTOR_VEHICLES": "12. Motor & Transport Laws",
    "RAILWAYS": "12. Motor & Transport Laws",
    "CARRIAGE_BY_AIR": "12. Motor & Transport Laws",
}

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


def extract_and_ingest_pdf(pdf_path, act_short, db_session):
    """
    Extracts sections from a legal PDF and directly inserts into PostgreSQL.
    No local .txt files are created.
    """
    print(f"\n🚀 Processing PDF: {os.path.basename(pdf_path)} → PostgreSQL ({act_short})")
    doc = fitz.open(pdf_path)
    full_text = ""
    
    for page in doc:
        full_text += page.get_text("text") + "\n"
        
    lines = full_text.split("\n")
    
    # Regex to detect Section beginnings: "1. Short title", "12A. Power of court"
    section_pattern = re.compile(r"^(\d+[a-zA-Z]*)\.\s+(.*)")
    
    act_name = ACT_NAMES.get(act_short, f"{act_short} Act")
    category = CATEGORY_MAP.get(act_short, "Other_Acts")
    
    current_sec = None
    current_title = ""
    current_content = []
    
    count = 0
    skipped = 0
    
    def save_section(sec_num, title, content_lines):
        """Insert or update a single section in PostgreSQL."""
        nonlocal count, skipped
        
        text = "\n".join(content_lines).strip()
        if len(text) < 15:
            skipped += 1
            return
        
        # Full section text with header
        full_text = f"{act_name}\nSection {sec_num} - {title}\n\n{text}"
        
        existing = db_session.query(LegalActSection).filter(
            LegalActSection.act_short == act_short,
            LegalActSection.section_number == sec_num
        ).first()
        
        if existing:
            existing.section_title = title
            existing.section_text = full_text
            existing.act_name = act_name
            existing.category = category
        else:
            new_sec = LegalActSection(
                act_short=act_short,
                act_name=act_name,
                section_number=sec_num,
                section_title=title,
                section_text=full_text,
                category=category
            )
            db_session.add(new_sec)
        
        count += 1
        if count % 100 == 0:
            db_session.commit()
            print(f"   → Inserted {count} sections...")
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        match = section_pattern.match(line)
        if match:
            # Save previous section
            if current_sec and current_content:
                save_section(current_sec, current_title, current_content)
                
            current_sec = match.group(1)
            current_title = match.group(2)
            current_content = [line]
        else:
            if current_sec:
               current_content.append(line)
               
    # Save the very last section
    if current_sec and current_content:
        save_section(current_sec, current_title, current_content)
    
    db_session.commit()
    print(f"✅ {act_short}: Extracted {count} sections into PostgreSQL. (Skipped {skipped} tiny sections)")
    return count


if __name__ == "__main__":
    print("=" * 60)
    print("LexAssist — PDF → PostgreSQL Direct Ingester")
    print("No local .txt files. Database is the single source of truth.")
    print("=" * 60)
    
    if not os.path.exists(RAW_PDF_DIR):
        os.makedirs(RAW_PDF_DIR)
        print(f"\n⚠️ Created folder: {RAW_PDF_DIR}")
        print("Download the official PDFs from https://www.indiacode.nic.in/")
        print("and place them in that folder!")
        sys.exit(0)
        
    pdf_files = [f for f in os.listdir(RAW_PDF_DIR) if f.endswith(".pdf")]
    
    if not pdf_files:
        print(f"\n⚠️ No PDFs found in {RAW_PDF_DIR}!")
        print("Please place the downloaded PDFs there and run again.")
        sys.exit(0)
    
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    
    # Initialize database
    init_db()
    db = SessionLocal()
    
    total = 0
    
    try:
        for pdf in sorted(pdf_files):
            act_short = pdf.replace(".pdf", "").upper()
            pdf_path = os.path.join(RAW_PDF_DIR, pdf)
            
            sections = extract_and_ingest_pdf(pdf_path, act_short, db)
            total += sections
            
            # Move to processed folder
            shutil.move(pdf_path, os.path.join(PROCESSED_DIR, pdf))
            print(f"   📁 Moved {pdf} → Processed_PDFs/")
        
        print(f"\n{'='*60}")
        print(f"🎉 Complete! Ingested {total} total sections from {len(pdf_files)} PDFs into PostgreSQL.")
        print(f"{'='*60}")
        print(f"\n💡 Next step: Run 'python build_index.py' to rebuild the FAISS+BM25 search index.")
        
    except Exception as e:
        db.rollback()
        print(f"\n❌ Database error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()
