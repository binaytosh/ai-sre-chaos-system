"""
conftest.py — pytest configuration for AI SRE CHAOS System tests.

Adds the project root to sys.path so `from app.xxx import ...` works
without needing an installed package.
"""
import sys
from pathlib import Path

# Insert project root so "app" package is importable
sys.path.insert(0, str(Path(__file__).parent.parent))
