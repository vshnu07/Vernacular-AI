from functools import lru_cache
from secrets import token_urlsafe

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Vernacular AI API"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./vernacular_ai.db"
    jwt_secret_key: str = token_urlsafe(32)
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b-instruct"
    bhashini_inference_url: str = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"
    bhashini_inference_api_key: str | None = None
    bhashini_en_te_service_id: str | None = None
    bhashini_te_en_service_id: str | None = None
    bhashini_en_tts_service_id: str | None = None
    bhashini_te_tts_service_id: str | None = None
    bhashini_en_asr_service_id: str | None = None
    bhashini_te_asr_service_id: str | None = None
    upload_directory: str = "data/uploads"
    vector_directory: str = "data/faiss_indexes"
    embedding_model: str = "intfloat/multilingual-e5-small"
    whisper_model: str = "tiny"
    whisper_model_directory: str = "data/whisper"
    whisper_cpu_threads: int = 4
    speech_provider: str = "local"
    huggingface_token: str | None = None
    huggingface_asr_model: str = "openai/whisper-large-v3"
    huggingface_asr_url: str = "https://router.huggingface.co/hf-inference/models/openai/whisper-large-v3"
    deepgram_api_key: str | None = None
    deepgram_stt_url: str = "https://api.deepgram.com/v1/listen"
    deepgram_tts_url: str = "https://api.deepgram.com/v2/speak"
    tts_provider: str = "browser"
    max_upload_bytes: int = 10_000_000

    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
