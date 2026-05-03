"""
Supreme Court AWS S3 Dataset Connector for LexAssist

Downloads and parses Indian Supreme Court Judgments metadata from the 
public AWS S3 bucket: s3://indian-supreme-court-judgments/
No AWS credentials required — the bucket is fully public.

Dataset: ~35K judgments from 1950-2025 (CC-BY-4.0 license)
Source: https://github.com/vanga/indian-supreme-court-judgments
"""

import os
import re
import io
import json
import datetime
import requests
from typing import List, Optional
from bs4 import BeautifulSoup

# S3 bucket base URL (public, no auth)
S3_BASE_URL = "https://indian-supreme-court-judgments.s3.amazonaws.com"

# Common Indian legal acts pattern for extraction
LEGAL_ACTS_PATTERN = re.compile(
    r'(Indian Penal Code|IPC|Bharatiya Nyaya Sanhita|BNS|'
    r'Code of Criminal Procedure|CrPC|Bharatiya Nagarik Suraksha Sanhita|BNSS|'
    r'Code of Civil Procedure|CPC|Constitution of India|'
    r'Indian Evidence Act|Bharatiya Sakshya Adhiniyam|'
    r'Motor Vehicles Act|Indian Contract Act|'
    r'Hindu Marriage Act|Muslim Personal Law|'
    r'Dowry Prohibition Act|Protection of Women|'
    r'Narcotic Drugs|NDPS|Prevention of Corruption|'
    r'Companies Act|Income Tax Act|GST|'
    r'Right to Information|RTI|Consumer Protection|'
    r'Arbitration|Negotiable Instruments|'
    r'Information Technology Act|IT Act|'
    r'SC/ST.*?Act|Scheduled Castes|'
    r'Arms Act|Explosives Act|'
    r'Prevention of Money Laundering|PMLA|'
    r'Insolvency and Bankruptcy|IBC)',
    re.IGNORECASE
)

# Section number pattern
SECTION_PATTERN = re.compile(
    r'[Ss]ection\s+(\d+[A-Za-z]?(?:\(\d+\))?)',
    re.IGNORECASE
)


def clean_html(html_text: str) -> str:
    """Remove HTML tags and clean up text."""
    if not html_text:
        return ""
    soup = BeautifulSoup(html_text, "html.parser")
    text = soup.get_text(separator=" ", strip=True)
    # Collapse multiple spaces/newlines
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def extract_acts(text: str) -> str:
    """Extract Indian legal act references from text."""
    if not text:
        return ""
    matches = LEGAL_ACTS_PATTERN.findall(text)
    unique_acts = list(dict.fromkeys(matches))  # Preserve order, remove dupes
    return ", ".join(unique_acts) if unique_acts else ""


def extract_sections(text: str) -> str:
    """Extract legal section numbers from text."""
    if not text:
        return ""
    matches = SECTION_PATTERN.findall(text)
    unique_sections = list(dict.fromkeys(matches))
    return ", ".join(unique_sections) if unique_sections else ""


def extract_case_type(title: str) -> str:
    """Infer case type from the title."""
    if not title:
        return "Unknown"
    title_upper = title.upper()
    if "CRIMINAL APPEAL" in title_upper:
        return "Criminal Appeal"
    elif "CIVIL APPEAL" in title_upper:
        return "Civil Appeal"
    elif "WRIT PETITION" in title_upper:
        return "Writ Petition"
    elif "SLP" in title_upper or "SPECIAL LEAVE" in title_upper:
        return "Special Leave Petition"
    elif "TRANSFER" in title_upper:
        return "Transfer Petition"
    elif "REVIEW" in title_upper:
        return "Review Petition"
    elif "CONTEMPT" in title_upper:
        return "Contempt Petition"
    elif "ORIGINAL SUIT" in title_upper:
        return "Original Suit"
    elif "APPEAL" in title_upper:
        return "Appeal"
    elif "PETITION" in title_upper:
        return "Petition"
    else:
        return "Other"


def download_parquet_for_year(year: int) -> Optional[bytes]:
    """
    Download the metadata Parquet file for a specific year from AWS S3.
    Returns raw bytes or None on failure.
    """
    url = f"{S3_BASE_URL}/metadata/parquet/year={year}/metadata.parquet"
    print(f"📥 Downloading metadata for year {year}...")
    print(f"   URL: {url}")
    
    try:
        response = requests.get(url, timeout=60, stream=True)
        if response.status_code == 200:
            data = response.content
            size_mb = len(data) / (1024 * 1024)
            print(f"   ✅ Downloaded {size_mb:.2f} MB")
            return data
        elif response.status_code == 404:
            print(f"   ⚠️ No data available for year {year}")
            return None
        else:
            print(f"   ❌ HTTP {response.status_code}")
            return None
    except requests.exceptions.Timeout:
        print(f"   ❌ Timeout downloading year {year}")
        return None
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None


def parse_parquet_to_cases(parquet_bytes: bytes, year: int) -> List[dict]:
    """
    Parse a Parquet file into a list of case dictionaries.
    Uses pyarrow for efficient reading.
    """
    import pyarrow.parquet as pq
    
    buffer = io.BytesIO(parquet_bytes)
    table = pq.read_table(buffer)
    df = table.to_pandas()
    
    cases = []
    for _, row in df.iterrows():
        title = str(row.get('title', '')) if row.get('title') else ''
        description = str(row.get('description', '')) if row.get('description') else ''
        raw_html = str(row.get('raw_html', '')) if row.get('raw_html') else ''
        
        # Clean HTML from description and raw_html
        clean_desc = clean_html(description) if '<' in description else description
        clean_raw = clean_html(raw_html) if raw_html else ''
        
        # Combine text fields for act/section extraction
        combined_text = f"{title} {clean_desc} {clean_raw}"
        
        # Extract petitioner and respondent
        petitioner = str(row.get('petitioner', '')) if row.get('petitioner') else ''
        respondent = str(row.get('respondent', '')) if row.get('respondent') else ''
        
        # Build case record
        case = {
            'case_id': str(row.get('case_id', '')) if row.get('case_id') else f"SC-{year}-{len(cases)}",
            'cnr': str(row.get('cnr', '')) if row.get('cnr') else None,
            'title': title,
            'petitioner': petitioner,
            'respondent': respondent,
            'court': 'Supreme Court of India',
            'judges': str(row.get('judge', '')) if row.get('judge') else '',
            'author_judge': str(row.get('author_judge', '')) if row.get('author_judge') else None,
            'citation': str(row.get('citation', '')) if row.get('citation') else None,
            'decision_date': str(row.get('decision_date', '')) if row.get('decision_date') else None,
            'disposal_nature': str(row.get('disposal_nature', '')) if row.get('disposal_nature') else None,
            'case_type': extract_case_type(title),
            'description': clean_desc[:10000] if clean_desc else None,  # Cap at 10K chars
            'acts': extract_acts(combined_text),
            'sections': extract_sections(combined_text),
            'year': year,
            'source_path': str(row.get('path', '')) if row.get('path') else None,
        }
        cases.append(case)
    
    return cases


def ingest_year(year: int, db_session) -> dict:
    """
    Download and ingest Supreme Court cases for a specific year.
    Returns a status dict with count and any errors.
    """
    from sc_models import SupremeCourtCase, IngestionLog
    
    # Check if already ingested
    existing = db_session.query(IngestionLog).filter(IngestionLog.year == year).first()
    if existing and existing.status == "completed":
        return {
            "year": year, 
            "status": "already_ingested", 
            "count": existing.cases_ingested
        }
    
    # Create or update ingestion log
    if not existing:
        existing = IngestionLog(year=year, status="in_progress", started_at=datetime.datetime.now(datetime.timezone.utc))
        db_session.add(existing)
    else:
        existing.status = "in_progress"
        existing.started_at = datetime.datetime.now(datetime.timezone.utc)
    db_session.commit()
    
    try:
        # Download parquet
        parquet_data = download_parquet_for_year(year)
        if not parquet_data:
            existing.status = "failed"
            existing.error_message = f"No data available for year {year}"
            db_session.commit()
            return {"year": year, "status": "no_data", "count": 0}
        
        # Parse parquet
        cases = parse_parquet_to_cases(parquet_data, year)
        print(f"   📋 Parsed {len(cases)} cases for year {year}")
        
        # Bulk insert (skip existing case_ids)
        inserted = 0
        for case_data in cases:
            existing_case = db_session.query(SupremeCourtCase).filter(
                SupremeCourtCase.case_id == case_data['case_id']
            ).first()
            
            if not existing_case:
                case_obj = SupremeCourtCase(**case_data)
                db_session.add(case_obj)
                inserted += 1
        
        db_session.commit()
        
        # Update ingestion log
        existing.status = "completed"
        existing.cases_ingested = inserted
        existing.completed_at = datetime.datetime.now(datetime.timezone.utc)
        existing.error_message = None
        db_session.commit()
        
        print(f"   ✅ Ingested {inserted} new cases for year {year}")
        return {"year": year, "status": "completed", "count": inserted}
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        existing.status = "failed"
        existing.error_message = str(e)
        db_session.commit()
        return {"year": year, "status": "failed", "count": 0, "error": str(e)}


def ingest_all_years(db_session, start_year: int = 1950, end_year: int = 2025) -> dict:
    """
    Ingest all available years of Supreme Court data.
    Returns summary of ingestion.
    """
    print(f"\n🚀 Starting Full Supreme Court Dataset Ingestion ({start_year}-{end_year})")
    print(f"   Source: {S3_BASE_URL}")
    print(f"   No AWS credentials needed — public bucket\n")
    
    results = []
    total_cases = 0
    
    for year in range(start_year, end_year + 1):
        result = ingest_year(year, db_session)
        results.append(result)
        total_cases += result.get("count", 0)
        
        # Flush after each year for progress tracking
        if result["status"] == "completed":
            print(f"   📊 Running total: {total_cases} cases ingested")
    
    print(f"\n🎉 Ingestion Complete! Total cases ingested: {total_cases}")
    return {
        "total_cases": total_cases,
        "years_processed": len(results),
        "results": results
    }


# CLI entrypoint for manual ingestion
if __name__ == "__main__":
    import sys
    from database import SessionLocal, init_db
    
    # Ensure tables exist
    from sc_models import SupremeCourtCase, IngestionLog  # noqa: F401
    init_db()
    
    db = SessionLocal()
    try:
        if len(sys.argv) > 1:
            # Ingest specific year
            year = int(sys.argv[1])
            result = ingest_year(year, db)
            print(f"\nResult: {json.dumps(result, indent=2)}")
        else:
            # Ingest all years
            result = ingest_all_years(db)
            print(f"\nSummary: {result['total_cases']} total cases across {result['years_processed']} years")
    finally:
        db.close()
