import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sentence_transformers import SentenceTransformer

models_to_test = [
    "Alibaba-NLP/gte-multilingual-base",
    "BAAI/bge-m3",
    "intfloat/multilingual-e5-base",
    "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
]

for m in models_to_test:
    print(f"\nTesting loading model: {m}...")
    try:
        model = SentenceTransformer(m, trust_remote_code=True)
        emb = model.encode("مرحبا بكم في نظام RAG", normalize_embeddings=True)
        print(f"SUCCESS! Loaded {m}, embedding dimension: {len(emb)}")
        break
    except Exception as e:
        print(f"FAILED to load {m}: {e}")
