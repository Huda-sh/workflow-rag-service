from sentence_transformers import SentenceTransformer
import torch
import sys

print("Device available:", "cuda" if torch.cuda.is_available() else "cpu")
print("Downloading Alibaba-NLP/gte-multilingual-base model...")
sys.stdout.flush()

try:
    model = SentenceTransformer("Alibaba-NLP/gte-multilingual-base")
    print("Download and load complete!")
except Exception as e:
    print(f"Error downloading model: {e}")
