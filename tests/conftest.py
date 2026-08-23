import os
os.environ["QDRANT_MODE"] = "memory"
os.environ["QDRANT_URL"] = ":memory:"

import pytest
from app.main import app
from app.api.deps import verify_api_key

# Override API key dependency during test runs so existing unit tests execute cleanly
app.dependency_overrides[verify_api_key] = lambda: None
