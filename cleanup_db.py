#!/usr/bin/env python3
"""
Скрипт для очистки дублирующихся баз данных и инициализации новой
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent


def cleanup_databases():
    """Удаление старых БД"""
    print("\n" + "=" * 60)
    print("🧹 Очистка старых баз данных")
    print("=" * 60)

    # Список файлов БД для удаления
    db_files = [
        BASE_DIR / "beauty_bot.db",
        BASE_DIR / "bot" / "beauty_bot.db",
    ]

    removed_count = 0
    for db_file in db_files:
        if db_file.exists():
            print(f"\n🗑️  Удаляем: {db_file}")
            try:
                db_file.unlink()
                print(f"✅ Удалено: {db_file.name}")
                removed_count += 1
            except Exception as e:
                print(f"❌ Ошибка при удалении {db_file}: {e}")
        else:
            print(f"⚠️  Не найдено: {db_file}")

    print("\n" + "=" * 60)
    print(f"✅ Очистка завершена! Удалено файлов: {removed_count}")
    print("=" * 60)

    print("\n📋 Следующие шаги:")
    print("   1️⃣  python seed_data.py          # Создать структуру и данные")
    print("   2️⃣  python update_owner_id.py    # Обновить Telegram ID владельцев")
    print("   3️⃣  python -m bot.main           # Запустить бота")
    print("\n")


if __name__ == '__main__':
    try:
        cleanup_databases()
    except KeyboardInterrupt:
        print("\n\n❌ Прервано пользователем")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        sys.exit(1)
