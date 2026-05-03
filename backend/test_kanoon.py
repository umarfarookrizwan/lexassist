"""Quick test to verify Indian Kanoon agent works"""
from kanoon_agent import detect_case_query, search_and_fetch_case, _search_via_duckduckgo, _search_via_kanoon_direct

# Test 1: Detection
queries = [
    "Janardan Reddy vs State",
    "Kesavananda Bharati vs State of Kerala",
    "What is IPC Section 302",
    "Summarize Vishaka vs State of Rajasthan case",
]

print("=" * 60)
print("TEST 1: Case Query Detection")
print("=" * 60)
for q in queries:
    result = detect_case_query(q)
    print(f"  '{q}' → {result}")

# Test 2: DuckDuckGo search
print("\n" + "=" * 60)
print("TEST 2: DuckDuckGo site:indiankanoon.org search")
print("=" * 60)
results = _search_via_duckduckgo("Janardan Reddy vs State", max_results=3)
if results:
    for r in results:
        print(f"  ✅ Found: {r['title']}")
        print(f"     Doc ID: {r['doc_id']}")
        print(f"     URL: {r['url']}")
        print(f"     Snippet: {r['snippet'][:150]}...")
        print()
else:
    print("  ❌ No results from DuckDuckGo")

# Test 3: Direct Kanoon search
print("\n" + "=" * 60)
print("TEST 3: Direct Indian Kanoon search")
print("=" * 60)
results2 = _search_via_kanoon_direct("Janardan Reddy vs State", max_results=3)
if results2:
    for r in results2:
        print(f"  ✅ Found: {r['title']}")
        print(f"     Doc ID: {r['doc_id']}")
        print(f"     URL: {r['url']}")
        print()
else:
    print("  ❌ No results from direct Kanoon search")

# Test 4: Full pipeline
print("\n" + "=" * 60)
print("TEST 4: Full search_and_fetch_case pipeline")
print("=" * 60)
chunks = search_and_fetch_case("Janardan Reddy vs State")
if chunks:
    for chunk in chunks:
        print(f"  ✅ Source: {chunk['source']}")
        print(f"     Content (first 300 chars): {chunk['content'][:300]}...")
        print()
else:
    print("  ❌ No chunks returned from full pipeline")

print("\n🏁 Test complete!")
