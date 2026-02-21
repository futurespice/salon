import os
from dataclasses import dataclass
from typing import List
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Абсолютный путь к корню проекта
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "beauty_bot.db"


@dataclass
class Config:
    bot_token: str
    admin_ids: List[int]
    database_path: str = str(DB_PATH)

    # Настройки напоминаний
    reminder_hours_before: int = 24  # За сколько часов напоминать
    min_cancel_hours: int = 3  # Минимум часов до отмены

    # Рабочие часы по умолчанию
    default_work_start: str = "09:00"
    default_work_end: str = "18:00"

    # Интервал проверки напоминаний (в минутах)
    reminder_check_interval: int = 60


def load_config() -> Config:
    return Config(
        bot_token=os.getenv("BOT_TOKEN"),
        admin_ids=[int(id) for id in os.getenv("ADMIN_IDS", "").split(",") if id]
    )