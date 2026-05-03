"""
Indian Kanoon Live Court Case Agent for LexAssist

Fetches real Supreme Court (and High Court) case details in real-time
from indiankanoon.org — no downloads, no local storage required.

When a user asks about any Indian court case, this agent:
1. Searches for the case using DuckDuckGo (site:indiankanoon.org)
2. Fetches the full judgment page from Indian Kanoon
3. Extracts key details (title, judges, date, judgment text)
4. Returns structured data that the LLM can summarize

This gives LexAssist access to MILLIONS of Indian court cases instantly.
"""

import re
import requests
from bs4 import BeautifulSoup
from typing import Optional, List, Dict
from urllib.parse import unquote

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
}


def detect_case_query(query: str) -> bool:
    """
    Detect if the user's query is asking about a specific court case.
    Returns True if the query looks like a case lookup request.
    """
    query_lower = query.lower()
    
    # Direct case name patterns: "X vs Y", "X v. Y", "X versus Y"
    has_vs = bool(re.search(r'\b(vs?\.?|versus)\b', query_lower))
    
    # Case-related keywords
    case_keywords = [
        'case', 'judgment', 'judgement', 'ruling', 'verdict', 
        'supreme court case', 'high court case', 'landmark case',
        'summarize the case', 'summarise the case', 'case details',
        'court decision', 'case law', 'precedent',
        'what happened in', 'tell me about the case',
        'explain the case', 'facts of the case',
        'case summary', 'court ruling'
    ]
    has_keyword = any(kw in query_lower for kw in case_keywords)
    
    # Only trigger for queries that explicitly mention cases or use "vs" patterns
    # Removed: is_short_keyword_search (was triggering on almost every query)
    
    return has_vs or has_keyword


def _search_via_duckduckgo(query: str, max_results: int = 3) -> List[Dict]:
    """
    Use the dedicated DDGS library to reliably bypass DuckDuckGo bot protections.
    Requires: pip install duckduckgo-search
    """
    results = []
    try:
        from duckduckgo_search import DDGS
        
        # Using general search terms instead of strict site: operators guarantees we get results.
        # Strict site operators often return zero results in the python API wrapper.
        search_query = f"{query} indian kanoon supreme court"
        
        with DDGS() as ddgs:
            ddg_results = list(ddgs.text(search_query, max_results=max_results))
            
            for res in ddg_results:
                title = res.get("title", "")
                snippet = res.get("body", "")
                href = res.get("href", "")
                
                # Extract Indian Kanoon doc ID from URL
                doc_id = None
                doc_match = re.search(r'indiankanoon\.org/doc/(\d+)', href)
                if doc_match:
                    doc_id = doc_match.group(1)
                else:
                    decoded_href = unquote(href)
                    doc_match2 = re.search(r'indiankanoon\.org/doc/(\d+)', decoded_href)
                    if doc_match2:
                        doc_id = doc_match2.group(1)
                
                if doc_id:
                    results.append({
                        "doc_id": doc_id,
                        "title": title,
                        "snippet": snippet[:500],
                        "url": f"https://indiankanoon.org/doc/{doc_id}/"
                    })
        
        print(f"  🔍 DuckDuckGo (via DDGS) site:indiankanoon.org → {len(results)} case(s) found")
        
    except ImportError:
        print("  ⚠️ CRITICAL ERROR: 'duckduckgo-search' library is not installed.")
        print("  ⚠️ Run: pip install duckduckgo-search")
    except Exception as e:
        import traceback
        err = traceback.format_exc()
        try:
            with open("kanoon_ddg_error.txt", "w") as f:
                f.write(err)
        except Exception:
            pass
        print(f"  ⚠️ DuckDuckGo DDGS search error: {e}")
    
    return results


def _search_via_kanoon_direct(query: str, max_results: int = 3) -> List[Dict]:
    """
    Direct search on indiankanoon.org. May occasionally be blocked by captcha.
    Used as a fallback or primary depending on reliability.
    """
    results = []
    try:
        response = requests.get(
            "https://indiankanoon.org/search/",
            params={"formInput": query, "pagenum": 0},
            headers=HEADERS,
            timeout=10
        )
        
        if response.status_code != 200:
            print(f"  ⚠️ Indian Kanoon search returned HTTP {response.status_code}")
            return results
        
        # Check for captcha page
        if "captcha" in response.text.lower() or "robot" in response.text.lower():
            print("  ⚠️ Indian Kanoon returned captcha, falling back to DuckDuckGo")
            return results
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        result_divs = soup.select(".result")
        
        for div in result_divs[:max_results]:
            title_el = div.select_one(".result_title a")
            if not title_el:
                continue
            
            href = title_el.get("href", "")
            title = title_el.get_text(strip=True)
            
            doc_match = re.search(r'/doc/(\d+)', href)
            doc_id = doc_match.group(1) if doc_match else None
            
            if not doc_id:
                continue
            
            snippet_el = div.select_one(".result_text") or div.select_one("span")
            snippet = snippet_el.get_text(strip=True)[:500] if snippet_el else ""
            
            results.append({
                "doc_id": doc_id,
                "title": title,
                "snippet": snippet,
                "url": f"https://indiankanoon.org/doc/{doc_id}/"
            })
        
        print(f"  🔍 Indian Kanoon direct search → {len(results)} case(s) found")
        
    except Exception as e:
        print(f"  ⚠️ Indian Kanoon direct search error: {e}")
    
    return results


def fetch_case_details(doc_id: str) -> Optional[Dict]:
    """
    Fetch full case details from Indian Kanoon by document ID.
    Extracts: title, court, judges, date, and judgment text.
    """
    try:
        url = f"https://indiankanoon.org/doc/{doc_id}/"
        response = requests.get(url, headers=HEADERS, timeout=15)
        
        if response.status_code != 200:
            print(f"  ⚠️ Indian Kanoon doc {doc_id} returned HTTP {response.status_code}")
            return None
        
        # Check for captcha
        if "captcha" in response.text.lower() and len(response.text) < 5000:
            print(f"  ⚠️ Indian Kanoon doc {doc_id} returned captcha page")
            return None
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Extract title
        title_el = soup.select_one("h2.doc_title") or soup.select_one(".doc_title")
        title = title_el.get_text(strip=True) if title_el else "Unknown Case"
        
        # Extract court info
        author_el = soup.select_one(".doc_author") or soup.select_one(".docsource_main")
        court_info = author_el.get_text(strip=True) if author_el else ""
        
        # Extract bench/judges
        bench_el = soup.select_one(".doc_bench")
        judges = bench_el.get_text(strip=True) if bench_el else ""
        
        # Extract citations
        cite_els = soup.select(".doc_citations .citation")
        citations = ", ".join([c.get_text(strip=True) for c in cite_els[:5]]) if cite_els else ""
        
        # Extract the main judgment text
        judgment_div = soup.select_one("#judgments") or soup.select_one(".judgments")
        
        if judgment_div:
            paragraphs = judgment_div.find_all(["p", "pre", "blockquote"])
            judgment_text = "\n\n".join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])
        else:
            # Fallback: get text from expanded view or main doc div
            main_content = soup.select_one(".expanded") or soup.select_one("#doc")
            if main_content:
                # Remove script and style tags
                for tag in main_content.select("script, style, .ad_doc"):
                    tag.decompose()
                judgment_text = main_content.get_text(separator="\n", strip=True)
            else:
                # Last resort: grab body text
                judgment_text = soup.get_text(separator="\n", strip=True)[:5000]
        
        # Clean up excessive whitespace
        judgment_text = re.sub(r'\n{3,}', '\n\n', judgment_text)
        
        # Truncate to ~4000 chars for LLM context window
        if len(judgment_text) > 4000:
            judgment_text = judgment_text[:4000] + "\n\n[... Judgment truncated. Full text: " + url + " ...]"
        
        result = {
            "doc_id": doc_id,
            "title": title,
            "court": court_info,
            "judges": judges,
            "citations": citations,
            "judgment_text": judgment_text,
            "url": url,
        }
        
        print(f"  📄 Fetched case: {title} ({len(judgment_text)} chars)")
        return result
        
    except requests.exceptions.Timeout:
        print(f"  ⚠️ Indian Kanoon doc {doc_id} fetch timed out")
        return None
    except Exception as e:
        print(f"  ⚠️ Indian Kanoon doc {doc_id} fetch error: {e}")
        return None


def search_and_fetch_case(query: str) -> List[Dict]:
    """
    Full pipeline: Search for a case + fetch judgment details.
    Uses a two-tier strategy:
      Tier 1: DuckDuckGo site:indiankanoon.org search (most reliable)
      Tier 2: Indian Kanoon direct search (fallback)
    Returns list of structured case chunks ready for LLM injection.
    """
    chunks = []
    
    # Extract the core case name from the query for better search
    # E.g., "Summarize the case Janardan Reddy vs State" -> "Janardan Reddy vs State"
    clean_query = query
    for prefix in ['summarize', 'summarise', 'explain', 'tell me about', 'what is', 'what was', 
                    'details of', 'facts of', 'the case of', 'the case', 'case']:
        clean_query = re.sub(rf'\b{prefix}\b', '', clean_query, flags=re.IGNORECASE)
    
    # Strip hanging articles
    clean_query = re.sub(r'^\s*(the|a|an)\s+', '', clean_query, flags=re.IGNORECASE)
    clean_query = clean_query.strip().strip('?.,!')
    
    if len(clean_query) < 4:
        clean_query = query  # Fallback to original if cleaning removed too much
    
    print(f"  🔎 Searching for case: '{clean_query}'")
    
    # Tier 1: DuckDuckGo (most reliable, avoids captchas)
    results = _search_via_duckduckgo(clean_query, max_results=3)
    
    # Tier 2: Direct Indian Kanoon search (fallback)
    if not results:
        print(f"  ↩️ Falling back to direct Indian Kanoon search...")
        results = _search_via_kanoon_direct(clean_query, max_results=3)
    
    if not results:
        err_log = f"query: {clean_query}\nDDG result length: {len(results)}\nFailed searches. Triggered error response."
        try:
            with open("kanoon_debug.txt", "w") as f:
                f.write(err_log)
        except Exception:
            pass
            
        print(f"  ❌ No case results found for: {clean_query}")
        return [{
            "rank": "Kanoon-Live-Error",
            "source": f"Indian Kanoon Search System",
            "content": f"System searched Indian Kanoon for '{clean_query}' but found ZERO results. The user might have misspelled the case name (e.g. 'Jannardan' instead of 'Janardan Reddy') or the case might not exist."
        }]
    
    # Fetch full details for the top result
    top_result = results[0]
    case = fetch_case_details(top_result["doc_id"])
    
    if case and case.get("judgment_text"):
        content_parts = [
            f"📌 Case Title: {case['title']}",
            f"🏛️ Court: {case['court']}" if case['court'] else "",
            f"👨‍⚖️ Judges/Bench: {case['judges']}" if case['judges'] else "",
            f"📝 Citations: {case['citations']}" if case['citations'] else "",
            f"🔗 Source: {case['url']}",
            f"\n--- JUDGMENT TEXT ---\n{case['judgment_text']}",
        ]
        content = "\n".join([p for p in content_parts if p])
        
        chunks.append({
            "rank": "Kanoon-Live-1",
            "source": f"Indian Kanoon (Live): {case['title']} — {case['url']}",
            "content": content
        })
    elif top_result.get("snippet"):
        # If we couldn't fetch the full page, at least use the search snippet
        chunks.append({
            "rank": "Kanoon-Live-1",
            "source": f"Indian Kanoon (Live): {top_result['title']} — {top_result['url']}",
            "content": f"Case: {top_result['title']}\nSummary: {top_result['snippet']}"
        })
    
    # Add remaining search results as secondary context
    for i, result in enumerate(results[1:3], 2):
        chunks.append({
            "rank": f"Kanoon-Live-{i}",
            "source": f"Indian Kanoon (Live): {result['title']} — {result['url']}",
            "content": f"Related Case: {result['title']}\nSnippet: {result['snippet'][:400]}"
        })
    
    return chunks
