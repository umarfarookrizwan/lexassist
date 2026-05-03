from search_engine import LegalSearchEngine
engine = LegalSearchEngine()
res = []
query = "what is bns section 358"
for r in engine.search(query, top_k=6):
    res.append(f"R{r['rank']}: {r['source']}\n   {r['content'][:150]}...\n")

with open("out.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(res))
