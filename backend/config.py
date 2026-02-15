from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MAIN_MODEL: str = "phi3:mini"
    OLLAMA_FAST_MODEL: str = "phi3:mini" 
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    DB_PATH: str = "data/crm.db"
    CHROMA_PATH: str = "data/chroma"
    WHISPER_MODEL: str = "base"
    MIN_CONFIDENCE_SCORE: float = 0.72
    LEAD_HOT_THRESHOLD: int = 70
    LEAD_WARM_THRESHOLD: int = 40

   # New Google Calendar integration fields
    GOOGLE_SERVICE_ACCOUNT_JSON: str = "service_account.json"
    GOOGLE_CALENDAR_ID: str = "real-estate-agent@lofty-seer-446017-r5.iam.gserviceaccount.com "

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()