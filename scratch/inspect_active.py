import httpx

doc_id = "doc-obigikhoji-y36pqmhk6mc"
url = f"http://127.0.0.1:8000/inspect-document/{doc_id}"

try:
    response = httpx.get(url, timeout=10.0)
    if response.status_code == 200:
        data = response.json()
        chunks = data.get("chunks", [])
        print(f"Total chunks retrieved: {len(chunks)}")
        
        found = False
        for i, chunk in enumerate(chunks):
            text = chunk.get("chunk_text", "")
            # Check for exact matches to narrow down the search
            if "يمنى" in text or "عتابا" in text or "52753" in text:
                print(f"\n========================================")
                print(f"FOUND IN CHUNK #{i}")
                print(f"========================================")
                print(text)
                print(f"========================================\n")
                found = True
        
        if not found:
            print("\nCould not find 'يمنى', 'عتابا', or '52753' in any of the extracted chunks.")
            # Let's do a search for parts of the name like "عتاب" or "يمن"
            print("Searching for partial name 'عتاب'...")
            for i, chunk in enumerate(chunks):
                text = chunk.get("chunk_text", "")
                if "عتاب" in text or "يمن" in text:
                    print(f"Found partial in Chunk #{i}:")
                    print(text[:200])
                    found = True
    else:
        print(f"Error: Server responded with status code {response.status_code}")
except Exception as e:
    print(f"Connection failed: {e}")
