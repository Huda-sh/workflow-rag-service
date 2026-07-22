from sentence_transformers import SentenceTransformer
import torch
import sys

print("Device available:", "cuda" if torch.cuda.is_available() else "cpu")
print("Downloading BAAI/bge-m3 model (this may take a few minutes as it is around 2.2GB)...")
sys.stdout.flush()

try:
    model = SentenceTransformer("BAAI/bge-m3")
    print("Download and load complete!")
except Exception as e:
    print(f"Error downloading model: {e}")
