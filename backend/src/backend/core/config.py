from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "ChainEscrow"
    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = "dev-secret-change-me-32-chars-minimum!!"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "chainescrow"

    CHAIN_ID: int = 84532
    RPC_URL: str = "https://sepolia.base.org"
    ESCROW_CONTRACT_ADDRESS: str = ""

    REDIS_URL: str = "redis://localhost:6379/0"

    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    ARBITRATOR_WALLET: str = "0x0000000000000000000000000000000000000000"
    RATELIMIT_ENABLED: bool = True

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.APP_ENV == "production":
            if self.SECRET_KEY.startswith("dev-") or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "SECRET_KEY must be a real secret (≥32 chars, not the dev default) "
                    "when APP_ENV=production"
                )
        return self
    

@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()