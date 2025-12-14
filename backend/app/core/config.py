from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    PROJECT_NAME: str
    DATABASE_URL: str

    JWT_SECRET: str
    JWT_ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    WEBAUTHN_RP_ID: str
    WEBAUTHN_RP_NAME: str
    WEBAUTHN_ORIGIN: AnyHttpUrl

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sentive = True
        extra = "ignore"

@lru_cache
def get_settings() -> Settings:
    return Settings() # type: ignore