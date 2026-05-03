"""
LexAssist — Hybrid Retrieval Index Builder (PostgreSQL-Powered)
Reads ALL legal sections directly from PostgreSQL instead of local .txt files.
Generates: FAISS vector index + BM25 keyword index + chunk mapping JSON.

PostgreSQL is the SINGLE SOURCE OF TRUTH. No local .txt files needed.
"""

import os
import sys
import json
import pickle
import re
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi

# Ensure backend imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, init_db
from models import LegalActSection

INDEX_DIR = "index"


def build_pipeline():
    print("🚀 Initializing LexAssist Hybrid Retrieval Pipeline (PostgreSQL → FAISS + BM25)...")
    os.makedirs(INDEX_DIR, exist_ok=True)

    # ─── 1. Load Data from PostgreSQL ───────────────────────────────────
    init_db()
    db = SessionLocal()

    try:
        total_sections = db.query(LegalActSection).count()
        print(f"📊 Found {total_sections} total sections in PostgreSQL database.")

        if total_sections == 0:
            print("❌ No sections found in PostgreSQL. Run ingest_acts_db.py first.")
            return

        # Fetch all sections in batches to avoid huge memory spikes
        BATCH_SIZE = 5000
        all_texts = []
        all_metadatas = []
        offset = 0

        while True:
            batch = db.query(LegalActSection).order_by(
                LegalActSection.act_short,
                LegalActSection.id
            ).offset(offset).limit(BATCH_SIZE).all()

            if not batch:
                break

            for sec in batch:
                # Build the text content for this section
                # Format: "Act Name\nSection Title\nSection Text"
                content_parts = []
                if sec.act_name:
                    content_parts.append(sec.act_name)
                if sec.section_title:
                    content_parts.append(f"Section {sec.section_number}: {sec.section_title}")
                if sec.section_text:
                    content_parts.append(sec.section_text)

                content = "\n".join(content_parts)
                if len(content.strip()) < 15:
                    continue

                all_texts.append(content)
                all_metadatas.append({
                    "source": f"{sec.act_short}_Sec_{sec.section_number}",
                    "act_short": sec.act_short,
                    "act_name": sec.act_name or sec.act_short,
                    "section_number": sec.section_number,
                    "section_title": sec.section_title or ""
                })

            offset += BATCH_SIZE
            print(f"   → Loaded {len(all_texts)} sections so far...")

        print(f"✅ Loaded {len(all_texts)} sections from PostgreSQL.")

    finally:
        db.close()

    if not all_texts:
        print("❌ No valid text content found. Exiting.")
        return

    # ─── 2. Semantic Chunking ───────────────────────────────────────────
    # Since each DB row is already a single section, we chunk long sections
    # into smaller pieces for fine-grained retrieval.
    print("✂️ Chunking sections for optimal retrieval...")

    from langchain_text_splitters import RecursiveCharacterTextSplitter

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=300,      # Small sizes for accurate legal paragraph extraction
        chunk_overlap=50,
        length_function=len,
    )

    chunked_texts = []
    chunked_metadatas = []

    for text, metadata in zip(all_texts, all_metadatas):
        if len(text) <= 350:
            # Short section — keep as-is (no splitting needed)
            chunked_texts.append(text)
            chunked_metadatas.append(metadata)
        else:
            # Long section — split into sub-chunks
            sub_chunks = text_splitter.split_text(text)
            for chunk in sub_chunks:
                chunked_texts.append(chunk)
                chunked_metadatas.append(metadata)

    print(f"✅ Generated {len(chunked_texts)} contextual chunks from {len(all_texts)} sections.")

    # ─── 3. Vector Embedding (FAISS) ────────────────────────────────────
    model_name = "all-MiniLM-L6-v2"  # Fast, lightweight SentenceTransformer
    print(f"🧠 Loading Embedding Model ({model_name})... This may take a minute first time.")
    model = SentenceTransformer(model_name)

    print("🔢 Encoding text into dense vectors (Semantic Meaning)...")
    embeddings = model.encode(chunked_texts, show_progress_bar=True, batch_size=256)
    embeddings = np.array(embeddings).astype('float32')

    dimension = embeddings.shape[1]
    faiss_index = faiss.IndexFlatL2(dimension)
    faiss_index.add(embeddings)
    faiss.write_index(faiss_index, os.path.join(INDEX_DIR, "legal_faiss.index"))
    print(f"✅ FAISS Vector Index saved. ({embeddings.shape[0]} vectors, {dimension}D)")

    # ─── 4. Keyword Indexing (BM25) ─────────────────────────────────────
    print("🔍 Building BM25 Index (Exact Keyword Search)...")
    tokenized_corpus = [re.findall(r'\w+', doc.lower()) for doc in chunked_texts]
    bm25 = BM25Okapi(tokenized_corpus)
    with open(os.path.join(INDEX_DIR, "bm25_index.pkl"), "wb") as f:
        pickle.dump(bm25, f)
    print("✅ BM25 Keyword Index saved.")

    # ─── 5. Metadata Mapping ───────────────────────────────────────────
    chunk_mapping = []
    for i, (text, metadata) in enumerate(zip(chunked_texts, chunked_metadatas)):
        chunk_mapping.append({
            "id": i,
            "content": text,
            "metadata": metadata
        })

    with open(os.path.join(INDEX_DIR, "chunk_mapping.json"), "w", encoding='utf-8') as f:
        json.dump(chunk_mapping, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*60}")
    print(f"🎉 Pipeline Complete! PostgreSQL → FAISS + BM25")
    print(f"   Sections: {len(all_texts)}")
    print(f"   Chunks:   {len(chunked_texts)}")
    print(f"   Vectors:  {embeddings.shape[0]} × {dimension}D")
    print(f"{'='*60}")


if __name__ == "__main__":
    build_pipeline()
