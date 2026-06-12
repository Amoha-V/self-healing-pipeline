"""conftest.py — shared pytest configuration"""
import os
import sys
import pytest

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(__file__))

# Set dummy env vars so tests don't require a real .env
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
os.environ.setdefault("GITHUB_TOKEN", "test-token")
os.environ.setdefault("GITHUB_REPO", "testuser/testrepo")
os.environ.setdefault("DRY_RUN", "true")
