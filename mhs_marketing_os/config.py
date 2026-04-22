"""
MHS Marketing OS — Global Configuration
All environment-driven. No hardcoded values.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).parent / ".env")

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
PROMPTS_DIR = BASE_DIR / "prompts"
MEMORY_DIR  = BASE_DIR / "memory"
OUTPUTS_DIR = BASE_DIR / "outputs"

# ── Anthropic ─────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

# ── Provider & Model ──────────────────────────────────────────────────────────
MODEL_PROVIDER: str    = os.getenv("MODEL_PROVIDER", "anthropic").lower()
MODEL_ID: str          = os.getenv("MODEL_ID", "claude-sonnet-4-5")
OLLAMA_BASE_URL: str   = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# ── Execution Mode ────────────────────────────────────────────────────────────
MOCK_MODE: bool = os.getenv("MOCK_MODE", "true").lower() == "true"

# ── Quality Control ───────────────────────────────────────────────────────────
QUALITY_THRESHOLD: float  = float(os.getenv("QUALITY_THRESHOLD", "9.0"))
MAX_REVISION_ATTEMPTS: int = int(os.getenv("MAX_REVISION_ATTEMPTS", "3"))

# ── Memory Paths ──────────────────────────────────────────────────────────────
BRAND_MEMORY_PATH: Path  = MEMORY_DIR / "brand_memory.json"
OUTPUT_LOG_PATH: Path    = OUTPUTS_DIR / "output_log.jsonl"


def validate_config() -> None:
    """Validate required configuration on startup. Exits with error if invalid."""
    errors = []

    if not ANTHROPIC_API_KEY and not MOCK_MODE and MODEL_PROVIDER == "anthropic":
        errors.append(
            "ANTHROPIC_API_KEY is not set.\n"
            "  → Copy .env.example to .env and add your API key, or switch MODEL_PROVIDER to ollama."
        )

    if not BRAND_MEMORY_PATH.exists():
        errors.append(
            f"brand_memory.json not found at: {BRAND_MEMORY_PATH}\n"
            "  → Ensure memory/brand_memory.json exists."
        )
    else:
        import json
        try:
            with open(BRAND_MEMORY_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            name = data.get("brand_name", "")
            tone = data.get("tone_of_voice", {}).get("primary_attributes", [])
            forbidden = data.get("forbidden_phrases", [])
            if not name or not tone or not forbidden:
                errors.append(
                    "brand_memory.json is missing required fields (brand_name, "
                    "tone_of_voice.primary_attributes, forbidden_phrases).\n"
                    "  → Please populate these fields."
                )
        except json.JSONDecodeError:
            errors.append("brand_memory.json is not valid JSON.")

    if errors:
        print("\n[CONFIG ERROR] MHS Marketing OS cannot start:\n")
        for e in errors:
            print(f"  ✗ {e}\n")
        sys.exit(1)

    # Ensure outputs dir exists
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
