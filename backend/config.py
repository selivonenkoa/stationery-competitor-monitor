"""
Конфигурация приложения
"""
import os
import logging
import sys
from pydantic import model_validator
from pydantic_settings import BaseSettings
from dotenv import dotenv_values, load_dotenv

load_dotenv()
_FILE_ENV = dotenv_values(".env")
_PLACEHOLDER_KEYS = {"", "your_proxy_api_key_here", "your_openai_api_key_here"}


def _usable_api_key(*candidates: str) -> str:
    """Первый ключ, который можно положить в HTTP-заголовок."""
    for candidate in candidates:
        key = (candidate or "").strip().strip('"').strip("'")
        if key in _PLACEHOLDER_KEYS or not key.isascii():
            continue
        return key
    return ""

# === Настройка логирования ===
def setup_logging():
    """Настройка логирования для всего приложения"""
    log_format = "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    
    # Основной логгер
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        datefmt=date_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Уменьшаем логи от сторонних библиотек
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("selenium").setLevel(logging.WARNING)
    logging.getLogger("WDM").setLevel(logging.WARNING)
    
    return logging.getLogger("competitor_monitor")

# Инициализация логгера
logger = setup_logging()


class Settings(BaseSettings):
    """Настройки приложения"""
    
    # ProxyAPI (OpenAI-совместимый)
    proxy_api_key: str = os.getenv("PROXY_API_KEY", "")
    proxy_api_base_url: str = "https://api.proxyapi.ru/openai/v1"
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_vision_model: str = os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini")
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # История
    history_file: str = "history.json"
    max_history_items: int = 10
    
    # Парсер
    parser_timeout: int = 45
    # Пусто: Chrome сообщает свою версию сам. Урезанный User-Agent сайт считает устаревшим браузером.
    parser_user_agent: str = ""
    competitor_url: str = "https://student33.net/"
    
    class Config:
        env_file = ".env"
        extra = "ignore"

    @model_validator(mode="after")
    def use_openai_when_proxy_key_missing(self):
        """Если ключ ProxyAPI не задан, берём OPENAI_API_KEY и официальный endpoint.

        Значение из .env важнее переменной окружения: в среде ключ иногда
        приходит с не-ASCII символом и ломает заголовок Authorization.
        """
        proxy_key = _usable_api_key(
            _FILE_ENV.get("PROXY_API_KEY", ""),
            self.proxy_api_key,
        )
        if proxy_key:
            self.proxy_api_key = proxy_key
            return self

        openai_key = _usable_api_key(
            _FILE_ENV.get("OPENAI_API_KEY", ""),
            os.getenv("OPENAI_API_KEY", ""),
        )
        if openai_key:
            self.proxy_api_key = openai_key
            if "proxyapi.ru" in self.proxy_api_base_url:
                self.proxy_api_base_url = "https://api.openai.com/v1"
        return self


settings = Settings()

