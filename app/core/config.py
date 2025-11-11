from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    encription_key: str 
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REDIS_URL: str

    class Config:
        env_file = '.env'

settings = Settings()
