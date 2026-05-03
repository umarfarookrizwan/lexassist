import os
import sys
import requests
from bs4 import BeautifulSoup
import time
import re

# Directory to store fetched cases
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)

# Important Public Landmark Indian Supreme Court Cases
LANDMARK_CASES = [
    {
        "title": "Kesavananda_Bharati_v_State_of_Kerala",
        "url": "https://indiankanoon.org/doc/257876/"
    },
    {
         "title": "Maneka_Gandhi_v_Union_of_India",
         "url": "https://indiankanoon.org/doc/1766147/"
    },
    {
        "title": "Vishaka_v_State_of_Rajasthan",
        "url": "https://indiankanoon.org/doc/1031794/"
    },
    {
        "title": "KS_Puttaswamy_v_Union_of_India_Privacy",
        "url": "https://indiankanoon.org/doc/91938676/"
    },
    {
       "title": "Navtej_Singh_Johar_v_Union_of_India_377",
       "url": "https://indiankanoon.org/doc/168671544/"
    }
]

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def clean_text(text):
    """Removes excessive newlines and javascript artifacts from web scraping."""
    text = re.sub(r'\n+', '\n', text)
    text = re.sub(r' +', ' ', text)
    return text.strip()

def fetch_kanoon_case(case):
    print(f"🌍 Fetching authentic Supreme Court Judgement: {case['title']}...")
    try:
        response = requests.get(case["url"], headers=headers)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'lxml')
        
        # IndianKanoon usually puts the main judgment text inside <div class="judgments">
        judgment_div = soup.find('div', class_='judgments')
        
        if not judgment_div:
            print(f"⚠️ Could not find judgment body for {case['title']}")
            return False

        # Extract text, removing script/style tags
        for script in judgment_div(["script", "style"]):
            script.extract()
            
        text = judgment_div.get_text(separator='\n')
        text = clean_text(text)

        # Truncate to first ~50,000 characters to prevent memory/token limits right now 
        # (Real DBs would chunk the entire >100 page document)
        text = text[:50000]

        filepath = os.path.join(DATA_DIR, f"{case['title']}.txt")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(text)
            
        print(f"✅ Downloaded & saved: {case['title']}.txt ({len(text)} chars)")
        return True
        
    except Exception as e:
        print(f"❌ Failed to fetch {case['title']}: {e}")
        return False

def main():
    print("--- LexAssist Document Ingestion Pipeline ---")
    print("Downloading real Indian Legal Precedents into the Vector Engine...\n")

    for case in LANDMARK_CASES:
        fetch_kanoon_case(case)
        # Be polite to the servers
        time.sleep(2)

    print("\n🎉 Download complete! Now triggering Vector Re-indexing...")

    import subprocess
    subprocess.run([sys.executable, "build_index.py"])

    print("🚀 LexAssist memory has been updated with genuine Indian Supreme Court case law.")

if __name__ == "__main__":
    main()
