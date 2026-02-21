import asyncio
import sys
from pathlib import Path

# Добавляем корневую директорию в путь
BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

import aiosqlite


async def update_owner_telegram_id():
    """Обновление telegram_id владельцев салонов"""
    # Используем абсолютный путь к БД
    db_path = str(BASE_DIR / "beauty_bot.db")

    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT so.*, s.name as salon_name 
            FROM salon_owners so
            JOIN salons s ON so.salon_id = s.id
            ORDER BY so.id
        """) as cursor:
            owners = await cursor.fetchall()

        print("\n" + "=" * 60)
        print("🔧 Обновление Telegram ID владельцев салонов")
        print("=" * 60)
        print("\n📝 Текущие владельцы:")
        print("-" * 60)

        for owner in owners:
            print(f"#{owner['id']} | {owner['salon_name']:30} | TG ID: {owner['telegram_id']}")

        print("-" * 60)
        print("\n💡 Как получить свой Telegram ID:")
        print("   1. Откройте бота @userinfobot в Telegram")
        print("   2. Нажмите /start")
        print("   3. Скопируйте ваш ID (например: 1688963145)")
        print("\n❌ Для выхода введите: 'exit' или 'q'\n")

        while True:
            try:
                # Спрашиваем номер салона
                salon_num = input("\n🏢 Введите номер салона (1, 2 или 3) или 'exit': ").strip()

                if salon_num.lower() in ['exit', 'q', 'quit']:
                    print("👋 Выход")
                    break

                salon_num = int(salon_num)

                if salon_num not in [1, 2, 3]:
                    print("❌ Введите число от 1 до 3")
                    continue

                # Находим владельца по номеру
                owner = next((o for o in owners if o['id'] == salon_num), None)

                if not owner:
                    print(f"❌ Салон #{salon_num} не найден")
                    continue

                print(f"\n✏️  Салон: {owner['salon_name']}")
                print(f"   Текущий Telegram ID: {owner['telegram_id']}")

                telegram_id = input("\n📱 Введите ваш Telegram ID (из @userinfobot): ").strip()

                if not telegram_id.isdigit():
                    print("❌ Telegram ID должен содержать только цифры")
                    continue

                telegram_id = int(telegram_id)

                # Подтверждение
                confirm = input(
                    f"\n⚠️  Вы уверены? Установить TG ID {telegram_id} для '{owner['salon_name']}'? (да/нет): ").strip().lower()

                if confirm not in ['да', 'yes', 'y', 'д']:
                    print("❌ Отменено")
                    continue

                await db.execute(
                    "UPDATE salon_owners SET telegram_id = ? WHERE id = ?",
                    (telegram_id, salon_num)
                )
                await db.commit()

                print(f"✅ Успешно! {owner['salon_name']} → TG ID: {telegram_id}")
                print(f"   Теперь вы можете использовать /admin в боте")

            except ValueError:
                print("❌ Неверный формат. Введите число.")
            except KeyboardInterrupt:
                print("\n\n👋 Прервано")
                break
            except Exception as e:
                print(f"❌ Ошибка: {e}")

        print("\n" + "=" * 60)
        print("📊 Финальное состояние:")
        print("=" * 60)

        # Показываем финальное состояние
        async with db.execute("""
            SELECT so.id, so.telegram_id, s.name as salon_name
            FROM salon_owners so
            JOIN salons s ON so.salon_id = s.id
            ORDER BY so.id
        """) as cursor:
            final_owners = await cursor.fetchall()

        for owner in final_owners:
            status = "✅" if owner['telegram_id'] > 999999999 else "⚠️"
            print(f"{status} #{owner['id']} | {owner['salon_name']:30} | TG ID: {owner['telegram_id']}")

        print("\n")


if __name__ == '__main__':
    asyncio.run(update_owner_telegram_id())