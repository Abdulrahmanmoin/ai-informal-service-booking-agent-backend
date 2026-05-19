from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    app_env: str = "dev"
    REDIS_URL:str

    SMTP_PORT:int
    SMTP_HOST:str
    SMTP_USER:str
    SMTP_PASSWORD:str

    SECRET_KEY:str
    ALGORITHM:str
    REFRESH_TOKEN_EXPIRE_DAYS:int
    ACCESS_TOKEN_EXPIRE_MINUTES:int

    CLOUDINARY_CLOUD_NAME:str
    CLOUDINARY_API_KEY:str
    CLOUDINARY_API_SECRET:str

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
