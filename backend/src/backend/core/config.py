from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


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
    


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()