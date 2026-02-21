import asyncio
import sys
from pathlib import Path

# Добавляем корневую директорию в путь
BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

from bot.database import Database
from datetime import datetime, timedelta


async def seed_database():
    """Заполнение БД для 2-3 салонов БЕЗ telegram_id"""
    # Используем абсолютный путь к БД
    db_path = str(BASE_DIR / "beauty_bot.db")

    # Инициализируем БД (создаем таблицы)
    print("🔄 Инициализация структуры базы данных...")
    db = Database(db_path)
    await db.init_db()
    print("✅ Структура БД создана")

    import aiosqlite
    async with aiosqlite.connect(db_path) as conn:
        print("\n➕ Добавление салонов...")

        # ============ САЛОНЫ ============
        salons = [
            ("Beauty Studio 'Алина'", "+996555111111", "г. Ош, ул. Ленина 123"),
            ("Салон 'Элегант'", "+996555222222", "г. Ош, ул. Курманжан Датка 45"),
            ("Beauty Lounge", "+996555333333", "г. Ош, мкр. Аэропорт, д. 12"),
        ]

        await conn.executemany("""
            INSERT INTO salons (name, phone, address) 
            VALUES (?, ?, ?)
        """, salons)

        print(f"✅ Добавлено {len(salons)} салонов")

        # ============ МАСТЕРА (БЕЗ telegram_id) ============
        print("➕ Добавление мастеров...")

        masters = [
            # Салон 1: Beauty Studio "Алина"
            (1, 'Алина Смирнова', 'Маникюр/Педикюр', '09:00', '18:00'),
            (1, 'Мария Иванова', 'Стрижки/Окрашивание', '10:00', '19:00'),
            (1, 'Ольга Петрова', 'Визаж/Брови', '09:00', '17:00'),
            (1, 'Елена Сидорова', 'Массаж/SPA', '11:00', '20:00'),

            # Салон 2: Элегант
            (2, 'Наталья Козлова', 'Маникюр/Педикюр', '09:00', '18:00'),
            (2, 'Ирина Морозова', 'Парикмахер', '09:00', '18:00'),
            (2, 'Светлана Волкова', 'Косметолог', '10:00', '19:00'),
            (2, 'Анна Новикова', 'Депиляция', '09:00', '17:00'),
            (2, 'Татьяна Соколова', 'Брови/Ресницы', '10:00', '18:00'),

            # Салон 3: Beauty Lounge
            (3, 'Виктория Лебедева', 'Маникюр', '09:00', '18:00'),
            (3, 'Екатерина Попова', 'Педикюр', '10:00', '19:00'),
            (3, 'Юлия Васильева', 'Парикмахер универсал', '09:00', '18:00'),
            (3, 'Дарья Федорова', 'Колорист', '11:00', '20:00'),
            (3, 'Анастасия Ким', 'Визажист', '10:00', '18:00'),
        ]

        await conn.executemany("""
            INSERT INTO masters (salon_id, name, specialization, work_start, work_end) 
            VALUES (?, ?, ?, ?, ?)
        """, masters)

        print(f"✅ Добавлено {len(masters)} мастеров")

        # ============ РАСПИСАНИЕ МАСТЕРОВ ============
        print("➕ Настройка расписания мастеров...")

        schedules = []

        # Алина не работает по воскресеньям (day_of_week: 6 = воскресенье)
        schedules.append((1, 6, 0, '09:00', '18:00'))

        # Мария работает с 10:00 в понедельник
        schedules.append((2, 0, 1, '10:00', '19:00'))

        # Светлана не работает по понедельникам
        schedules.append((7, 0, 0, '10:00', '19:00'))

        if schedules:
            await conn.executemany("""
                INSERT INTO master_schedule (master_id, day_of_week, is_working, work_start, work_end) 
                VALUES (?, ?, ?, ?, ?)
            """, schedules)
            print(f"✅ Добавлено {len(schedules)} особых расписаний")

        # ============ ВЫХОДНЫЕ ДНИ ============
        print("➕ Настройка выходных дней...")

        days_off = []
        today = datetime.now()

        # Ольга в отпуске через 5 дней на 3 дня
        vacation_start = today + timedelta(days=5)
        for i in range(3):
            day = vacation_start + timedelta(days=i)
            days_off.append((3, day.strftime('%Y-%m-%d'), 'Отпуск'))

        if days_off:
            await conn.executemany("""
                INSERT INTO master_days_off (master_id, date, reason) 
                VALUES (?, ?, ?)
            """, days_off)
            print(f"✅ Добавлено {len(days_off)} выходных дней")

        # ============ УСЛУГИ ============
        print("➕ Добавление услуг...")

        services_salon1 = [
            # Маникюр/Педикюр
            (1, 'Маникюр классический', 60, 500),
            (1, 'Маникюр + гель-лак', 90, 700),
            (1, 'Педикюр классический', 90, 800),
            (1, 'Педикюр + покрытие', 120, 1000),
            (1, 'Наращивание ногтей', 120, 1200),
            (1, 'Снятие гель-лака', 30, 200),

            # Стрижки/Окрашивание
            (1, 'Стрижка женская', 60, 600),
            (1, 'Стрижка мужская', 45, 400),
            (1, 'Окрашивание корней', 90, 1200),
            (1, 'Окрашивание полное', 120, 1500),
            (1, 'Мелирование', 150, 2000),
            (1, 'Укладка', 45, 400),

            # Визаж/Брови
            (1, 'Макияж дневной', 60, 800),
            (1, 'Макияж вечерний', 90, 1200),
            (1, 'Оформление бровей', 30, 300),
            (1, 'Ламинирование бровей', 60, 600),

            # Массаж/SPA
            (1, 'Массаж лица', 60, 700),
            (1, 'SPA-уход', 90, 1000),
        ]

        services_salon2 = [
            (2, 'Маникюр + гель-лак', 90, 700),
            (2, 'Педикюр аппаратный', 90, 900),
            (2, 'Стрижка женская', 60, 700),
            (2, 'Стрижка мужская', 45, 500),
            (2, 'Омбре/Балаяж', 180, 2500),
            (2, 'Чистка лица', 90, 1200),
            (2, 'Депиляция ног', 60, 1000),
            (2, 'Депиляция бикини', 30, 500),
            (2, 'Ламинирование ресниц', 90, 1000),
            (2, 'Наращивание ресниц', 120, 1200),
        ]

        services_salon3 = [
            (3, 'Маникюр SPA', 90, 800),
            (3, 'Педикюр SPA', 120, 1200),
            (3, 'Стрижка горячими ножницами', 90, 800),
            (3, 'Укладка на мероприятие', 60, 800),
            (3, 'Шатуш', 180, 2300),
            (3, 'Airtouch', 240, 3500),
            (3, 'Макияж свадебный', 120, 2000),
        ]

        all_services = services_salon1 + services_salon2 + services_salon3

        await conn.executemany("""
            INSERT INTO services (salon_id, name, duration, price) 
            VALUES (?, ?, ?, ?)
        """, all_services)

        print(f"✅ Добавлено {len(all_services)} услуг")

        # ============ ВЛАДЕЛЬЦЫ САЛОНОВ (ЗАМЕНИТЬ ID!) ============
        print("➕ Добавление владельцев салонов...")

        # ⚠️ ЗАМЕНИТЕ эти telegram_id на реальные ID владельцев!
        owners = [
            (1, 999999991, 'Администратор Салона 1', '+996555111111'),
            (2, 999999992, 'Администратор Салона 2', '+996555222222'),
            (3, 999999993, 'Администратор Салона 3', '+996555333333'),
        ]

        await conn.executemany("""
            INSERT INTO salon_owners (salon_id, telegram_id, name, phone)
            VALUES (?, ?, ?, ?)
        """, owners)

        print(f"✅ Добавлено {len(owners)} владельцев")

        await conn.commit()

        # ============ СТАТИСТИКА ============
        print("\n" + "=" * 60)
        print("✅ База данных успешно заполнена!")
        print("=" * 60)
        print(f"\n📊 Статистика:")
        print(f"   🏢 Салонов: {len(salons)}")
        print(f"   👥 Мастеров: {len(masters)} (все ожидают регистрации)")
        print(f"   💇 Услуг: {len(all_services)}")
        print(f"   👔 Владельцев: {len(owners)}")

        print(f"\n📋 Детали по салонам:")
        for i, salon in enumerate(salons, 1):
            master_count = sum(1 for m in masters if m[0] == i)
            service_count = sum(1 for s in all_services if s[0] == i)
            print(f"\n   {i}. {salon[0]}")
            print(f"      📍 {salon[2]}")
            print(f"      📞 {salon[1]}")
            print(f"      👥 Мастеров: {master_count}")
            print(f"      💇 Услуг: {service_count}")

        print("\n" + "=" * 60)
        print("📝 ИНСТРУКЦИЯ ДЛЯ ЗАПУСКА")
        print("=" * 60)

        print("\n1️⃣ Обновите Telegram ID владельцев салонов:")
        print("   python update_owner_id.py")

        print("\n2️⃣ Запустите бота:")
        print("   python -m bot.main")

        print("\n3️⃣ Регистрация мастера:")
        print("   • Мастер использует /register")
        print("   • Вводит свой номер телефона")
        print("   • Владелец получает уведомление")
        print("   • Владелец в /admin одобряет запрос")
        print("   • Мастер получает подтверждение")

        print("\n" + "=" * 60)

        # Выводим список мастеров для удобства
        print("\n📝 Список мастеров по салонам:")
        print("-" * 60)
        for i, salon in enumerate(salons, 1):
            print(f"\n🏢 {salon[0]}:")
            for master in masters:
                if master[0] == i:
                    print(f"   • {master[1]} ({master[2]})")
        print("-" * 60)
        print("\n")


if __name__ == '__main__':
    asyncio.run(seed_database())