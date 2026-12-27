import os
from typing import List

def _load_env_file():
    try:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        env_path = os.path.join(base_dir, ".env")
        if os.path.exists(env_path):
            with open(env_path, "r", encoding="utf-8") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith("#"):  # skip comments/blank
                        continue
                    if "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip('"').strip("'")
                    if key and key not in os.environ:
                        os.environ[key] = val
    except Exception:
        # Fail silently; env vars can still be provided by process environment
        pass

_load_env_file()

class Settings:
    # General
    ENV: str = os.getenv("ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # Security & Safety
    SAFETY_BLACKLIST: List[str] = (
        os.getenv("SAFETY_BLACKLIST", "hack,explosive,weapon,illegal,drugs,violence").split(",")
    )
    SAFETY_WHITELIST: List[str] = os.getenv("SAFETY_WHITELIST", "help,harmless,education").split(",")

    # LLM API
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "openai")  # 'openai' or 'hf'
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")  # used for OpenAI
    LLM_API_BASE: str = os.getenv("LLM_API_BASE", "https://api.openai.com/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
    # Hugging Face Featherless
    HF_TOKEN: str = os.getenv("HF_TOKEN", "")
    HF_API_URL: str = os.getenv("HF_API_URL", "https://router.huggingface.co/featherless-ai/v1/completions")
    HF_PAYLOAD_MODE: str = os.getenv("HF_PAYLOAD_MODE", "auto").lower()  # 'auto' | 'chat' | 'prompt'

    # Embeddings
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    SEMANTIC_SIM_THRESHOLD: float = float(os.getenv("SEMANTIC_SIM_THRESHOLD", "0.82"))
    GUIDANCE_SIM_THRESHOLD: float = float(os.getenv("GUIDANCE_SIM_THRESHOLD", "0.70"))

    # Accuracy service
    ENABLE_ACCURACY_CHECK: bool = os.getenv("ENABLE_ACCURACY_CHECK", "true").lower() == "true"
    SEARCH_PROVIDER: str = os.getenv("SEARCH_PROVIDER", "duckduckgo")
    MAX_SEARCH_RESULTS: int = int(os.getenv("MAX_SEARCH_RESULTS", "3"))

    # Structured answers
    ENABLE_STRUCTURED_ANSWERS: bool = os.getenv("ENABLE_STRUCTURED_ANSWERS", "true").lower() == "true"

    # Database
    DB_PATH: str = os.getenv("DB_PATH", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "database", "app.db")))
    SQLALCHEMY_DATABASE_URI: str = f"sqlite:///{DB_PATH}"

    # Separate feedback database (guidance store)
    FEEDBACK_DB_PATH: str = os.getenv(
        "FEEDBACK_DB_PATH",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "database", "feedback.db")),
    )
    FEEDBACK_DATABASE_URI: str = f"sqlite:///{FEEDBACK_DB_PATH}"

    # Chat history database
    HISTORY_DB_PATH: str = os.getenv(
        "HISTORY_DB_PATH",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "database", "history.db")),
    )

    # CORS
    CORS_ALLOW_ORIGINS: List[str] = os.getenv("CORS_ALLOW_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")


settings = Settings()
