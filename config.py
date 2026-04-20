from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    BOT_TOKEN: str
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/vpnbot"
    ADMIN_IDS: list[int] = []
    MINI_APP_URL: str = "https://your-mini-app.com"
    NEWS_CHANNEL_URL: str = "https://t.me/your_channel"
    TRIAL_DAYS: int = 2

    class Config:
        env_file = ".env"


settings = Settings()
