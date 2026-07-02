"""Central app settings, loaded from environment variables / .env."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""

    OLLAMA_MODEL: str = "stock-advisor"
    OLLAMA_HOST: str = "http://localhost:11434"

    IBKR_GATEWAY_URL: str = "https://localhost:5000/v1/api"
    QUESTRADE_REFRESH_TOKEN: str = ""

    MARKET_DATA_PROVIDER: str = "yfinance"
    FRED_API_KEY: str = "your-fred-api-key-here"

    CORS_ORIGINS: str = "http://localhost:3000"
    ENV: str = "development"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
