import os
import pytest

# Ensure tests use in-memory Qdrant client to prevent locking errors when server is running
os.environ["QDRANT_URL"] = ":memory:"
