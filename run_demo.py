import httpx
import os

# API configuration
BASE_URL = "http://127.0.0.1:8000"
INDEX_URL = f"{BASE_URL}/index-document"
DELETE_URL = f"{BASE_URL}/delete-document"
HEALTH_URL = f"{BASE_URL}/health"

def run_demo():
    print("1. Checking service health...")
    try:
        health_resp = httpx.get(HEALTH_URL, timeout=30.0)
        print(f"Health check status code: {health_resp.status_code}")
        print(f"Health check response: {health_resp.json()}\n")
    except Exception as e:
        print(f"Error connecting to service. Is it running on port 8000? {e}")
        return

    # Create a temporary file to upload
    temp_filename = "temp_demo_doc.txt"
    with open(temp_filename, "w", encoding="utf-8") as f:
        f.write(
            "Artificial intelligence (AI) is intelligence demonstrated by machines, "
            "as opposed to natural intelligence displayed by animals including humans. "
            "Leading AI textbooks define the field as the study of intelligent agents. "
            "Retrieval-Augmented Generation (RAG) is a technique used to improve the accuracy "
            "and reliability of generative AI models by fetching facts from external sources."
        )

    print("2. Uploading and indexing document...")
    try:
        with open(temp_filename, "rb") as f:
            files = {"file": (temp_filename, f, "text/plain")}
            data = {
                "title": "AI and RAG Quick Intro",
                "tags": "ai,rag,test",
                "document_id": "demo-doc-12345"
            }
            resp = httpx.post(INDEX_URL, files=files, data=data, timeout=None)
            
        print(f"Index status code: {resp.status_code}")
        print(f"Index response: {resp.json()}\n")
        
    except Exception as e:
        print(f"Error during upload: {e}")
    finally:
        # Clean up temporary file
        if os.path.exists(temp_filename):
            os.remove(temp_filename)

    print("3. Deleting the indexed document...")
    try:
        payload = {"document_id": "demo-doc-12345"}
        resp = httpx.post(DELETE_URL, json=payload, timeout=30.0)
        print(f"Delete status code: {resp.status_code}")
        print(f"Delete response: {resp.json()}\n")
    except Exception as e:
        print(f"Error during deletion: {e}")

if __name__ == "__main__":
    run_demo()
