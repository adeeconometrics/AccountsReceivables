"""Root conftest.py - Sets up test environment before any imports.

This file must be at the project root to ensure TESTING=1 is set
before any src modules are imported during test collection.
"""

import os

# Set TESTING=1 before any src modules are imported
os.environ["TESTING"] = "1"
