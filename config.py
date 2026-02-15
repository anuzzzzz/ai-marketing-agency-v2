"""
AI Marketing Agency - Configuration
====================================
Centralized configuration management
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
REFERENCE_LIBRARY_DIR = BASE_DIR / "reference_library"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
(REFERENCE_LIBRARY_DIR / "films").mkdir(parents=True, exist_ok=True)
(REFERENCE_LIBRARY_DIR / "brands").mkdir(parents=True, exist_ok=True)

# API Keys
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")

# Database
CHECKPOINT_DB_PATH = os.getenv("CHECKPOINT_DB_PATH", str(DATA_DIR / "checkpoints.db"))

# LLM Settings
LLM_MODEL = "claude-sonnet-4-20250514"
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 4096

# Search Settings
MAX_SEARCH_RESULTS = 10

# Validation
def validate_config():
    """Validate that required configuration is present."""
    missing = []
    
    if not ANTHROPIC_API_KEY:
        missing.append("ANTHROPIC_API_KEY")
    if not TAVILY_API_KEY:
        missing.append("TAVILY_API_KEY")
    
    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
    
    return True
