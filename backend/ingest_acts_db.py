"""
LexAssist — PostgreSQL Database Act Ingestion
Reads scraped JSON files from `extracted_datasets/` and natively
injects the verbatim legal text into the PostgreSQL database.
"""

import json
import os
import sys

# Ensure backend imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, init_db
from models import LegalActSection
from sentence_transformers import SentenceTransformer
import numpy as np

# Initialize embedding model (Dimension 384)
model = SentenceTransformer("all-MiniLM-L6-v2")

def get_embedding(text):
    """Calculates semantic vector for a given string."""
    if not text: return None
    try:
        return model.encode([text])[0].tolist()
    except Exception as e:
        print(f"Embedding error: {e}")
        return None

# Paths
JSON_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "extracted_datasets")

def ingest_from_json(json_file, db_session):
    """Read a JSON file and upsert sections into the DB."""
    
    if not os.path.exists(json_file):
        print(f"❌ File not found: {json_file}")
        return 0
    
    with open(json_file, "r", encoding="utf-8") as f:
        sections = json.load(f)
    
    count = 0
    skipped = 0
    
    print(f"📂 Scanning {len(sections)} sections in {os.path.basename(json_file)}...")

    for sec in sections:
        try:
            act_short = sec.get("act_short", "Unknown").strip()
            sec_num = str(sec.get("section_number", "Unknown")).strip()
            title = sec.get("section_title", "").strip()
            text = sec.get("section_text", "").strip()
            act_name = sec.get("act", "").strip()
            
            if not text or len(text) < 15:
                skipped += 1
                continue
                
            # Check if it already exists to prevent duplicates
            existing = db_session.query(LegalActSection).filter(
                LegalActSection.act_short == act_short,
                LegalActSection.section_number == sec_num
            ).first()

            if existing:
                # Upsert
                existing.section_title = title
                existing.section_text = text
                existing.act_name = act_name
                # Regenerate embedding if missing
                if existing.embedding is None:
                    existing.embedding = get_embedding(f"{title} {text}")
            else:
                # Insert
                embedding = get_embedding(f"{title} {text}")
                new_sec = LegalActSection(
                    act_short=act_short,
                    act_name=act_name,
                    section_number=sec_num,
                    section_title=title,
                    section_text=text,
                    embedding=embedding
                )
                db_session.add(new_sec)

            count += 1
            
            # Commit in batches of 100 for speed
            if count % 100 == 0:
                db_session.commit()
                print(f"  ... inserted {count} sections")
        except Exception as e:
            db_session.rollback()
            print(f"Error inserting section {sec.get('section_number')}: {e}")

    # Final commit
    try:
        db_session.commit()
    except:
        db_session.rollback()
        
    print(f"  ✅ Finished {os.path.basename(json_file)}: Successfully injected {count} sections. (Skipped {skipped} nulls)")
    return count

def ingest_from_txt_dir(directory, db_session):
    """Scan a directory for .txt files and upsert into the DB."""
    if not os.path.exists(directory):
        return 0
    
    count = 0
    print(f"\n📂 Scanning .txt files in {directory}...")
    
    for root, _, files in os.walk(directory):
        for file in files:
            if not file.endswith('.txt'): continue
            
            filepath = os.path.join(root, file)
            act_short = os.path.basename(root).upper() # folder name, e.g., 'BNS'
            
            try:
                # Naive parse based on BNS_Sec_123.txt format or standard layout
                filename_parts = file.replace('.txt', '').split('_')
                sec_num = filename_parts[-1] if len(filename_parts) > 1 else "Unknown"
                
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read().strip()
                
                if len(content) < 15: continue
                
                # Try to extract actual title from first line, else generic
                lines = content.split('\n', 2)
                act_name = lines[0] if len(lines) > 0 else f"{act_short} Act"
                title = lines[1] if len(lines) > 1 else f"Section {sec_num}"
                
                existing = db_session.query(LegalActSection).filter(
                    LegalActSection.act_short == act_short,
                    LegalActSection.section_number == sec_num
                ).first()

                if existing:
                    existing.section_title = title
                    existing.section_text = content
                    existing.act_name = act_name
                    if existing.embedding is None:
                        existing.embedding = get_embedding(f"{title} {content}")
                else:
                    embedding = get_embedding(f"{title} {content}")
                    new_sec = LegalActSection(
                        act_short=act_short,
                        act_name=act_name,
                        section_number=sec_num,
                        section_title=title,
                        section_text=content,
                        embedding=embedding
                    )
                    db_session.add(new_sec)

                count += 1
                if count % 100 == 0:
                    db_session.commit()
                    print(f"  ... inserted {count} sections")
            except Exception as e:
                db_session.rollback()
                print(f"Skipping {file}: {e}")

    try:
        db_session.commit()
    except:
        db_session.rollback()
        
    print(f"  ✅ Finished {directory}: Injected {count} sections.")
    return count

def main():
    print("🚀 LexAssist Direct PostgreSQL DB Ingestion — Starting...")
    
    init_db()
    db = SessionLocal()
    total = 0
    
    try:
        # 1. Recursive Scan of the entire 'data' directory
        data_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        
        # We look for any folder that contains .txt files
        for root, dirs, files in os.walk(data_root):
            # Ignore special folders
            if any(skip in root for skip in ["Raw_PDFs", "Processed_PDFs", "Case_Laws", "index"]):
                continue
                
            # If the current folder contains txt files, process it
            if any(f.endswith('.txt') for f in files):
                total += ingest_from_txt_dir(root, db)

        # 2. Ingest from the combined JSON (legacy support)
        combined = os.path.join(JSON_DIR, "all_acts_sections.json")
        if os.path.exists(combined):
            total += ingest_from_json(combined, db)
            
        print(f"\n{'='*50}")
        print(f"🎉 Ingestion complete! Successfully injected {total} total sections into the PostgreSQL database.")
        print(f"{'='*50}")

    except Exception as e:
        db.rollback()
        print(f"❌ Database error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    main()
