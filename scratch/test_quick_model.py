from sentence_transformers import SentenceTransformer

model_name = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
print(f"Testing loading {model_name}...")
model = SentenceTransformer(model_name)
emb = model.encode("مرحبا بكم في نظام RAG", normalize_embeddings=True)
print(f"SUCCESS! Loaded {model_name}, vector dim: {len(emb)}")
