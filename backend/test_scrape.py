import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import unquote

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
}

log = []

# Test DuckDuckGo
query = "Janardan Reddy"
search_query = f"site:indiankanoon.org {query}"
ddg_url = "https://html.duckduckgo.com/html/"

try:
    log.append("--- DUCKDUCKGO TEST ---")
    resp = requests.post(ddg_url, data={"q": search_query}, headers=HEADERS, timeout=10)
    log.append(f"HTTP Status: {resp.status_code}")
    log.append(f"Response Size: {len(resp.text)}")
    soup = BeautifulSoup(resp.text, "html.parser")
    results = soup.select(".result")
    log.append(f"Found .result elements: {len(results)}")
    
    if len(results) == 0:
        log.append("Page title: " + (soup.title.string if soup.title else "No Title"))
        log.append("Snippet of text: " + resp.text[:500].replace('\n', ' '))
except Exception as e:
    log.append(f"DDG Error: {e}")

# Test Kanoon Direct
try:
    log.append("\n--- KANOON DIRECT TEST ---")
    resp2 = requests.get("https://indiankanoon.org/search/", params={"formInput": query, "pagenum": 0}, headers=HEADERS, timeout=10)
    log.append(f"HTTP Status: {resp2.status_code}")
    log.append(f"Response Size: {len(resp2.text)}")
    has_captcha = "captcha" in resp2.text.lower() or "robot" in resp2.text.lower()
    log.append(f"Has Captcha Keyword: {has_captcha}")
    
    soup2 = BeautifulSoup(resp2.text, "html.parser")
    results2 = soup2.select(".result")
    log.append(f"Found .result elements: {len(results2)}")
    if len(results2) == 0:
        log.append("Page title: " + (soup2.title.string if soup2.title else "No Title"))
        log.append("Snippet of text: " + resp2.text[:500].replace('\n', ' '))
except Exception as e:
    log.append(f"Kanoon Error: {e}")

with open("scrape_log.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(log))
