import os
import json
import urllib.request
import re

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

def fetch_json_from_url(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"Failed to fetch {url}: {e}")
        return []

def download_civil_acts():
    """
    Downloads pristine, highly-structured JSONs from the CivicTech-India repository.
    This avoids HuggingFace's noisy PDF datasets.
    """
    print("🚀 Connecting to CivicTech-India Open Source Legal Repositories...")
    
    # Repositories for structured JSON acts
    sources = {
        "IPC": "https://raw.githubusercontent.com/civictech-India/Indian-Law-Penal-Code-Json/master/ipc.json",
        "CrPC": "https://raw.githubusercontent.com/civictech-India/Indian-Law-Penal-Code-Json/master/crpc.json",
        "EVIDENCE": "https://raw.githubusercontent.com/civictech-India/Indian-Law-Penal-Code-Json/master/iea.json"
    }
    
    acts_names = {
        "IPC": "Indian Penal Code, 1860",
        "CrPC": "Code of Criminal Procedure, 1973",
        "EVIDENCE": "Indian Evidence Act, 1872"
    }

    total_downloaded = 0

    for act_code, url in sources.items():
        print(f"\n📥 Fetching structured data for {act_code}...")
        os.makedirs(os.path.join(DATA_DIR, act_code), exist_ok=True)
        
        data = fetch_json_from_url(url)
        if not data:
            continue
            
        count = 0
        for row in data:
            # CivicTech schema: "Section" or "section", "section_title", "section_desc"
            sec = str(row.get("Section", row.get("section", "Unknown"))).strip()
            title = str(row.get("section_title", "")).strip()
            desc = str(row.get("section_desc", "")).strip()
            
            if not desc or len(desc) < 10:
                continue
                
            filename = f"{act_code}_Sec_{sec}.txt"
            filepath = os.path.join(DATA_DIR, act_code, filename)
            
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"{acts_names[act_code]}\nSection {sec} - {title}\n\n{desc}")
            
            count += 1
            
        print(f"✅ Successfully extracted {count} clean, pristine sections for {act_code}!")
        total_downloaded += count

    print("\n=======================================================")
    print(f"🎉 SUCCESS: {total_downloaded} total clean sections written to backend/data/ !")
    print("=======================================================")
    print("⚠️  NOTE regarding BNSS and BSA:")
    print("Because BNSS and BSA were only enacted in Late 2023, they are currently only available ")
    print("as raw government PDF books across the internet (which crashed the HF scraper earlier).")
    print("Once open-source communities finish digitizing these PDFs into JSON formats, we ")
    print("can simply add their URLs to this script!")
    print("\n👉 Next step: Run `python ingest_acts_db.py` to push all the newly downloaded IPC & CrPC sections into PostgreSQL.")

if __name__ == "__main__":
    download_civil_acts()
