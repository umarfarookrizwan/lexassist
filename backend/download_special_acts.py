import os
import time
import urllib.request
from urllib.error import HTTPError
try:
    from bs4 import BeautifulSoup
except ImportError:
    print("Please run: pip install beautifulsoup4 lxml")
    exit(1)

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# Act Name -> Indian Kanoon full document ID or Main link
# We will crawl the main document, find all 'section' links, and download them.
SPECIAL_ACTS = {
    # MODULE 1: Critical Criminal/Special Laws
    "NDPS": "https://indiankanoon.org/doc/1727139/",      # NDPS Act
    "UAPA": "https://indiankanoon.org/doc/1352467/",      # UAPA Act
    "PMLA": "https://indiankanoon.org/doc/106362879/",    # PMLA Act
    
    # MODULE 2: Civil Laws
    "CONTRACT": "https://indiankanoon.org/doc/1713918/",  # Indian Contract Act, 1872
    "TPA": "https://indiankanoon.org/doc/515323/",        # Transfer of Property Act, 1882
    "SRA": "https://indiankanoon.org/doc/1671917/",       # Specific Relief Act, 1963
    "LIMITATION": "https://indiankanoon.org/doc/830430/", # Limitation Act, 1963
    "EASEMENTS": "https://indiankanoon.org/doc/82950642/",# Indian Easements Act, 1882
}

def fetch_html(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.read().decode('utf-8')
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None

def scrape_act_sections(act_short, main_url):
    print(f"\n🚀 Connecting to Indian Kanoon to extract {act_short}...")
    act_dir = os.path.join(DATA_DIR, act_short)
    os.makedirs(act_dir, exist_ok=True)
    
    html = fetch_html(main_url)
    if not html: return
    
    soup = BeautifulSoup(html, "html.parser")
    # Indian Kanoon typically puts section links in a specific div or standard a tags.
    # Searching for links containing '/doc/' that mention "Section"
    import re
    links = []
    for a in soup.find_all('a', href=True):
        text = a.text.strip()
        if '/doc/' in a['href'] and re.match(r'^\d+[a-zA-Z]*\.$', text):
            sec_title = "Section " + text.replace('.', '')
            if a.next_sibling and isinstance(a.next_sibling, str):
                sec_title += " - " + a.next_sibling.strip(' \t\n—-')
            links.append((sec_title, "https://indiankanoon.org" + a['href']))
            
    # De-duplicate
    unique_links = {}
    for title, link in links:
        if link not in unique_links:
            unique_links[link] = title
            
    print(f"✅ Found {len(unique_links)} sections for {act_short}. Downloading...")
    
    count = 0
    for link, title in unique_links.items():
        sec_num = ''.join(filter(str.isdigit, title))
        if not sec_num: continue
        
        # Adding a minor delay so Indian Kanoon doesn't block the IP
        time.sleep(1) 
        
        sec_html = fetch_html(link)
        if not sec_html: continue
        
        sec_soup = BeautifulSoup(sec_html, "html.parser")
        doc_main = sec_soup.find("div", class_="docsource_main") or sec_soup.find("div", class_="judgments")
        
        if doc_main:
            text = doc_main.get_text(separator="\n", strip=True)
            filepath = os.path.join(act_dir, f"{act_short}_Sec_{sec_num}.txt")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"{act_short}\n{title}\n\n{text}")
            count += 1
            if count % 20 == 0:
                print(f"  ... Extracted {count} sections")
                
    print(f"🎉 Successfully extracted {count} sections for {act_short}!")

if __name__ == "__main__":
    print("WARNING: Scraping Indian Kanoon natively. Please ensure stable internet.")
    for act, url in SPECIAL_ACTS.items():
        scrape_act_sections(act, url)
    print("\n👉 Next step: Run `python ingest_acts_db.py` to push these heavily guarded laws into PostgreSQL.")
