"""
pytest configuration for the AI Licensing Expert test suite.
"""

import sys
from pathlib import Path

# Add src/ to Python path so tests can import licensing_expert
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
