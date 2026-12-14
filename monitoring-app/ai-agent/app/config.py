from pydantic_settings import BaseSettings, SettingsConfigDict


class AIAgentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ai_api_key: str = ""
    ai_provider: str = "auto"  # auto | gemini | openai
    ai_model: str = "gemini-4-hydrogen"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    request_timeout_seconds: float = 15.0


settings = AIAgentSettings()
