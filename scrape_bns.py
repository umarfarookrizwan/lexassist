"""
LexAssist — Indian Law Acts Scraper (Selenium)
Scrapes BNS, BNSS, IPC, CrPC sections from IndiaCode.
Saves structured JSON for ingestion into the LexAssist Vector DB.
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
import re
import os

# ===== CONFIGURATION =====
ACTS = {
    "BNS": {
        "name": "Bharatiya Nyaya Sanhita, 2023",
        "url": "https://www.indiacode.nic.in/handle/123456789/19904",
        "prefix": "BNS"
    },
    "BNSS": {
        "name": "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "url": "https://www.indiacode.nic.in/handle/123456789/19905",
        "prefix": "BNSS"
    },
    "IPC": {
        "name": "Indian Penal Code, 1860",
        "url": "https://www.indiacode.nic.in/handle/123456789/2263",
        "prefix": "IPC"
    },
    "CrPC": {
        "name": "Code of Criminal Procedure, 1973",
        "url": "https://www.indiacode.nic.in/handle/123456789/1611",
        "prefix": "CrPC"
    }
}

OUTPUT_DIR = "extracted_datasets"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def setup_driver():
    """Initialize Chrome WebDriver with headless options."""
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    driver.set_page_load_timeout(30)
    return driver


def clean_text(text):
    """Remove footnotes, amendment notes, and extra whitespace."""
    # Remove footnote markers like [1], [2], etc.
    text = re.sub(r'\[\d+\]', '', text)
    # Remove amendment notes like "Ins. by Act 10 of 2009" etc.
    text = re.sub(r'\b(Ins|Subs|Rep|Added|Omitted)\.\s*by\s+Act.*?(?=\n|\.\s)', '', text)
    # Remove "1. " numbering artifacts at start
    text = re.sub(r'^\d+\.\s*', '', text)
    # Clean extra whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    return text.strip()


def extract_section_number(title):
    """Extract section number from title string."""
    match = re.search(r'Section\s+(\d+[A-Za-z]*)', title, re.IGNORECASE)
    if match:
        return match.group(1)
    return "Unknown"


def scrape_act_sections(driver, act_key, act_info):
    """Scrape all sections for a given act from IndiaCode."""
    print(f"\n{'='*60}")
    print(f"🏛️  Scraping: {act_info['name']}")
    print(f"{'='*60}")
    
    sections_data = []
    
    try:
        # Navigate to the act page
        print(f"📡 Loading: {act_info['url']}")
        driver.get(act_info['url'])
        time.sleep(5)
        
        # Try to find the "Sections" tab/link
        try:
            sections_tab = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, 
                    "//a[contains(text(),'Section') or contains(text(),'SECTION')]"
                ))
            )
            # Check if we need to click a "Sections" tab first
            tab_links = driver.find_elements(By.XPATH, 
                "//a[contains(@href,'section') or contains(text(),'Sections')]")
            if tab_links:
                for tab in tab_links:
                    if 'section' in tab.text.lower() and 'tab' not in tab.text.lower():
                        continue
                    try:
                        tab.click()
                        time.sleep(3)
                        break
                    except:
                        pass
        except:
            print("⚠️  No sections tab found, trying direct section links...")
        
        # Collect all section links
        section_links = driver.find_elements(By.XPATH, 
            "//a[contains(text(),'Section ') or contains(text(),'SECTION ')]")
        
        if not section_links:
            # Try alternate selectors
            section_links = driver.find_elements(By.XPATH,
                "//a[contains(@href, 'section') or contains(@href, 'Section')]")
        
        # Extract URLs first to avoid stale element references
        section_urls = []
        for link in section_links:
            try:
                href = link.get_attribute("href")
                text = link.text.strip()
                if href and text and ("section" in text.lower() or "Section" in text):
                    section_urls.append({"url": href, "link_text": text})
            except:
                continue
        
        print(f"📋 Found {len(section_urls)} section links")
        
        if len(section_urls) == 0:
            print("⚠️  No section links found via Selenium. Trying page source parsing...")
            # Fallback: parse page source directly
            page_source = driver.page_source
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(page_source, "html.parser")
            
            for a_tag in soup.find_all("a", href=True):
                text = a_tag.get_text(strip=True)
                if re.search(r'Section\s+\d+', text, re.IGNORECASE):
                    full_url = a_tag['href']
                    if not full_url.startswith("http"):
                        full_url = "https://www.indiacode.nic.in" + full_url
                    section_urls.append({"url": full_url, "link_text": text})
            
            print(f"📋 Found {len(section_urls)} sections via HTML parsing")
        
        # Visit each section page
        for i, sec in enumerate(section_urls):
            try:
                print(f"  [{i+1}/{len(section_urls)}] Scraping: {sec['link_text'][:60]}...")
                driver.get(sec['url'])
                time.sleep(2)
                
                # Extract title
                title = ""
                try:
                    h2_elements = driver.find_elements(By.TAG_NAME, "h2")
                    if h2_elements:
                        title = h2_elements[0].text.strip()
                    if not title:
                        h1_elements = driver.find_elements(By.TAG_NAME, "h1")
                        if h1_elements:
                            title = h1_elements[0].text.strip()
                except:
                    title = sec['link_text']
                
                if not title:
                    title = sec['link_text']
                
                # Extract content - try multiple selectors
                content = ""
                content_selectors = [
                    (By.CLASS_NAME, "act-content"),
                    (By.CLASS_NAME, "section-content"),
                    (By.CLASS_NAME, "akn-section"),
                    (By.CLASS_NAME, "akn-content"),
                    (By.ID, "section-content"),
                    (By.XPATH, "//div[contains(@class,'content')]"),
                    (By.XPATH, "//div[contains(@class,'section')]"),
                    (By.TAG_NAME, "article"),
                ]
                
                for selector_type, selector_value in content_selectors:
                    try:
                        elements = driver.find_elements(selector_type, selector_value)
                        if elements:
                            content = elements[0].text.strip()
                            if len(content) > 20:
                                break
                    except:
                        continue
                
                # Fallback: grab all paragraph text from the main body
                if len(content) < 20:
                    try:
                        body_paragraphs = driver.find_elements(By.TAG_NAME, "p")
                        content = "\n".join([p.text for p in body_paragraphs if len(p.text.strip()) > 10])
                    except:
                        pass
                
                if not content or len(content) < 10:
                    print(f"    ⚠️  No content found, skipping...")
                    continue
                
                # Clean the content
                content = clean_text(content)
                section_num = extract_section_number(title)
                
                sections_data.append({
                    "act": act_info['name'],
                    "act_short": act_key,
                    "section_number": section_num,
                    "section_title": title,
                    "section_text": content
                })
                
                print(f"    ✅ Scraped: Section {section_num} ({len(content)} chars)")
                
            except Exception as e:
                print(f"    ❌ Error at section {i}: {str(e)[:80]}")
                continue
        
    except Exception as e:
        print(f"❌ Fatal error scraping {act_key}: {e}")
    
    return sections_data


def main():
    print("🚀 LexAssist Indian Law Scraper — Starting...")
    print(f"📋 Acts to scrape: {', '.join(ACTS.keys())}")
    
    driver = setup_driver()
    all_sections = []
    
    try:
        for act_key, act_info in ACTS.items():
            sections = scrape_act_sections(driver, act_key, act_info)
            all_sections.extend(sections)
            
            # Save per-act JSON
            act_file = os.path.join(OUTPUT_DIR, f"{act_key.lower()}_sections.json")
            with open(act_file, "w", encoding="utf-8") as f:
                json.dump(sections, f, indent=2, ensure_ascii=False)
            print(f"💾 Saved {len(sections)} sections to {act_file}")
    
    finally:
        driver.quit()
    
    # Save combined JSON
    combined_file = os.path.join(OUTPUT_DIR, "all_acts_sections.json")
    with open(combined_file, "w", encoding="utf-8") as f:
        json.dump(all_sections, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*60}")
    print(f"🎉 SCRAPING COMPLETE!")
    print(f"📊 Total sections scraped: {len(all_sections)}")
    for act_key in ACTS:
        count = len([s for s in all_sections if s['act_short'] == act_key])
        print(f"   {act_key}: {count} sections")
    print(f"💾 Combined file: {combined_file}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
