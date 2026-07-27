import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.vector_db import VectorDBService

def test():
    vdb = VectorDBService()
    # 1. Ensure collection with size 768
    print("Testing ensure_collection(768)...")
    vdb.ensure_collection(768)
    info1 = vdb.client.get_collection("knowledge_base")
    print(f"Collection created, vectors size: {info1.config.params.vectors.size}")

    # 2. Ensure collection with size 1024 (should trigger auto recreation!)
    print("Testing ensure_collection(1024)...")
    vdb.ensure_collection(1024)
    info2 = vdb.client.get_collection("knowledge_base")
    print(f"Collection auto-recreated, new vectors size: {info2.config.params.vectors.size}")
    assert info2.config.params.vectors.size == 1024, "Failed to resize collection to 1024!"
    print("Test PASSED successfully!")

if __name__ == "__main__":
    test()
