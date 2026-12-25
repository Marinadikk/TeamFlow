from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    DATABASE_URL: str = "postgresql+psycopg2://teamflow:your-db-password@localhost:5432/teamflow"
    
    # JWT
    JWT_SECRET_KEY: str = "your-secret-key-change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    
    # Application
    ENVIRONMENT: str = "development"
    API_PREFIX: str = "/api"
    
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)


settings = Settings()
