from pathlib import Path
import os
ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus"
MODEL = "gpt-6-luna"
EMBED_MODEL = "text-embedding-3-small"
OUTPUT_TOKENS = 1800
RATE_IN, RATE_OUT, RATE_EMBED = 0.10, 0.50, 0.02
TOP_K, MAX_TOOLS = 5, 5

def load_env():
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.lstrip().startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

def secret():
    load_env()
    value = os.getenv("OPENAI_API_KEY", "").strip()
    if not value or "REMPLACER" in value:
        raise RuntimeError("Ajoutez votre clé réelle dans .env avant un appel API.")
    return value
