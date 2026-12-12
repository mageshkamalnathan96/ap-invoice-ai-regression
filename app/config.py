"""Application settings, read from environment variables (see .env.example)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    """Minimal .env loader so the project has no extra dependency for it."""
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()

APP_ENV = os.getenv("APP_ENV", "dev")  # dev | test | prod
DB_PATH = os.getenv("DB_PATH", str(BASE_DIR / "ap_demo.db"))

# --- AI settings -----------------------------------------------------------
# LLM_PROVIDER: mock (offline, deterministic) | ollama | openai (any OpenAI-compatible API)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# --- AP business rules -----------------------------------------------------
TAX_RATE = float(os.getenv("TAX_RATE", "0.13"))  # Ontario HST
PRICE_TOLERANCE_PCT = float(os.getenv("PRICE_TOLERANCE_PCT", "2.0"))
AMOUNT_TOLERANCE = 0.02  # rounding tolerance in dollars
DUPLICATE_WINDOW_DAYS = 7
ANOMALY_Z_THRESHOLD = 3.0
ANOMALY_MIN_HISTORY = 5

# Approval matrix: invoice total (incl. tax) -> minimum approver role
APPROVAL_MATRIX = [
    (5_000.00, "AP_CLERK"),
    (25_000.00, "AP_MANAGER"),
    (100_000.00, "FINANCE_DIRECTOR"),
    (float("inf"), "CFO"),
]
ROLE_RANK = {"AP_CLERK": 1, "AP_MANAGER": 2, "FINANCE_DIRECTOR": 3, "CFO": 4}
