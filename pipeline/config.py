import os
from pathlib import Path
from dotenv import load_dotenv

# Load env variables from .env file if it exists
load_dotenv()

# Root directory of the project
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Output directories
OUTPUT_DIR = PROJECT_ROOT / "outputs"
LOGS_DIR = PROJECT_ROOT / ".ai_logs"

# Ensure directories exist
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Stated Investment Thesis
INVESTMENT_THESIS = {
    "statement": (
        "Capital-efficient B2B vertical AI agents that replace labor-intensive workflows "
        "in traditional, low-digitized SMB and mid-market industries (e.g., logistics, HVAC/construction, "
        "legal, healthcare clinics, local services) rather than horizontal productivity tools."
    ),
    "dimensions": [
        {
            "name": "B2B Vertical Focus",
            "weight": 25,
            "description": "Targeting a specific, well-defined industry vertical rather than broad horizontal use cases."
        },
        {
            "name": "Workflow Replacement",
            "weight": 25,
            "description": "Replaces actual human labor/workflow hours rather than just acting as a copilot or writing assistant."
        },
        {
            "name": "Traditional/Low-Digitized SMB Target",
            "weight": 25,
            "description": "Serves industries historically slow to adopt software (HVAC, local clinics, logistics, trade, etc.) where AI creates new tech-enablement opportunities."
        },
        {
            "name": "Capital Efficiency & Viability",
            "weight": 25,
            "description": "Potential to scale with lean operations, high gross margins, defensible data/workflow lock-in, and clear GTM strategy without needing $100M in foundational model training."
        }
    ]
}

# API configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Default model selection
DEFAULT_GEMINI_MODEL = "gemini-1.5-flash" # High speed, low cost, native structured JSON
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_ANTHROPIC_MODEL = "claude-3-5-haiku-20241022"
