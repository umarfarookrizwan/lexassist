import os
import json
import re
import numpy as np
from sentence_transformers import SentenceTransformer
from sqlalchemy import text
from database import SessionLocal

class LegalSearchEngine:
    def __init__(self, index_dir="index", model_name="all-MiniLM-L6-v2"):
        print("⚡ Booting Legal Hybrid Search Engine (PostgreSQL Mode)...")
        # 1. Load Embedding Model
        self.model = SentenceTransformer(model_name)
        print("✅ Legal Hybrid Search Engine ready.")

    def search(self, query: str, top_k: int = 10):
        print(f"\n🔍 Searching PostgreSQL for: '{query}'")
        
        # --- 1. LEGAL THESAURUS (Query Expansion) ---
        expanded_query = query.lower()
        thesaurus = {
            "harass": "outrage modesty sexual harassment gesture insult",
            "harassing": "outraging modesty sexual harassment gesture insult",
            "eve teasing": "outrage modesty",
            "staring": "voyeurism",
            "following": "stalking",
            "fake promise": "deceitful means false promise to marry",
            "cheating": "cheating forgery",
            "hit and run": "rash or negligent driving",
            "kidnap": "kidnapping abduction"
        }
        
        for key, value in thesaurus.items():
            if key in query.lower():
                expanded_query += f" {value}"
                
        is_punishment_query = any(word in expanded_query for word in ["punishment", "penalty", "jail", "fine", "prison", "years"])
        
        # 1. Get embedding for expanded query
        query_vector = self.model.encode([expanded_query]).tolist()
        
        # 2. PostgreSQL Vector Search (Cosine Similarity)
        # We use pgvector's <=> operator (cosine distance) 
        # Score = 1 - distance
        db = SessionLocal()
        try:
            # Hybrid-ish Ranking: 
            # 1. Vector similarity (Primary)
            # 2. Metadata boost (Secondary)
            
            # We use a raw SQL query for pgvector features
            vector_str = "[" + ",".join(map(str, query_vector)) + "]"
            
            sql = text(f"""
                SELECT 
                    id, 
                    act_short, 
                    section_title, 
                    section_text,
                    (1 - (embedding <=> '{vector_str}')) AS similarity
                FROM legal_act_sections
                WHERE embedding IS NOT None
                ORDER BY similarity DESC
                LIMIT :limit
            """)
            
            db_results = db.execute(sql, {"limit": top_k * 2}).fetchall()
            
            results = []
            for rank, row in enumerate(db_results):
                score = row.similarity
                
                # --- METADATA ROUTING BOOSTER ---
                # Boost BNS penal sections if it's a punishment query
                if is_punishment_query and row.act_short == "BNS":
                    score *= 1.5 
                
                results.append({
                    "rank": rank + 1,
                    "content": f"{row.section_title}\n{row.section_text}",
                    "source": row.act_short,
                    "score": score
                })
            
            # Re-sort based on boosted scores
            results = sorted(results, key=lambda x: x["score"], reverse=True)[:top_k]
            
            # Re-rank for display
            for i, res in enumerate(results):
                res["rank"] = i + 1
                
            return results
        except Exception as e:
            print(f"❌ Database search failed: {e}")
            return []
        finally:
            db.close()

# Quick manual testing
if __name__ == "__main__":
    engine = LegalSearchEngine()
    results = engine.search("Can bare breach of commercial contract be considered 420?")
    for r in results:
        print(f"\n--- Rank {r['rank']} [{r['source']}] (Score: {r['score']:.4f}) ---")
        print(r['content'][:200] + "...")
