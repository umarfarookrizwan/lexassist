"""
LexAssist — JSON to Backend Data Ingestion
Reads scraped JSON files and creates individual .txt files
in backend/data/ for FAISS + BM25 indexing.
"""

import json
import os
import re

# Paths
JSON_DIR = "extracted_datasets"
DATA_DIR = os.path.join("backend", "data")

def sanitize_filename(text):
    """Make a safe filename from section title."""
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'\s+', '_', text)
    return text[:80]

def ingest_from_json(json_file):
    """Read a JSON file and create .txt files in backend/data/."""
    
    if not os.path.exists(json_file):
        print(f"❌ File not found: {json_file}")
        return 0
    
    with open(json_file, "r", encoding="utf-8") as f:
        sections = json.load(f)
    
    count = 0
    for sec in sections:
        act_short = sec.get("act_short", "Unknown")
        sec_num = sec.get("section_number", "Unknown")
        title = sec.get("section_title", "")
        text = sec.get("section_text", "")
        act_name = sec.get("act", "")
        
        if not text or len(text) < 15:
            continue
        
        # Build the .txt file content
        file_content = f"""{act_name}
Section {sec_num}
{title}

{text}
"""
        
        # Create filename
        filename = f"{act_short}_Sec_{sec_num}.txt"
        filepath = os.path.join(DATA_DIR, filename)
        
        # Skip if already exists
        if os.path.exists(filepath):
            print(f"  ⏭️  Already exists: {filename}")
            continue
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(file_content)
        
        print(f"  ✅ Created: {filename} ({len(text)} chars)")
        count += 1
    
    return count


def main():
    print("🚀 LexAssist Data Ingestion — Starting...")
    os.makedirs(DATA_DIR, exist_ok=True)
    
    total = 0
    
    # Try combined file first
    combined = os.path.join(JSON_DIR, "all_acts_sections.json")
    if os.path.exists(combined):
        print(f"\n📂 Ingesting from: {combined}")
        total += ingest_from_json(combined)
    else:
        # Try individual act files
        for act in ["bns", "bnss", "ipc", "crpc"]:
            act_file = os.path.join(JSON_DIR, f"{act}_sections.json")
            if os.path.exists(act_file):
                print(f"\n📂 Ingesting from: {act_file}")
                total += ingest_from_json(act_file)
    
    print(f"\n{'='*50}")
    print(f"🎉 Ingestion complete! Created {total} new .txt files in {DATA_DIR}/")
    print(f"👉 Next step: Run 'python backend/build_index.py' to rebuild FAISS + BM25 indexes")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
