import aiosqlite
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import random
import string


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.db = aiosqlite

    async def init_db(self):
        """Инициализация базы данных"""
        async with aiosqlite.connect(self.db_path) as db:
            # Салоны
            await db.execute("""
                CREATE TABLE IF NOT EXISTS salons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    phone TEXT,
                    address TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Мастера
            await db.execute("""
                CREATE TABLE IF NOT EXISTS masters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    salon_id INTEGER NOT NULL,
                    telegram_id INTEGER UNIQUE,
                    name TEXT NOT NULL,
                    specialization TEXT,
                    work_start TEXT DEFAULT '09:00',
                    work_end TEXT DEFAULT '18:00',
                    is_active BOOLEAN DEFAULT 1,
                    FOREIGN KEY (salon_id) REFERENCES salons(id)
                )
            """)

            # График работы мастеров по дням недели
            await db.execute("""
                CREATE TABLE IF NOT EXISTS master_schedule (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    master_id INTEGER NOT NULL,
                    day_of_week INTEGER NOT NULL,
                    is_working BOOLEAN DEFAULT 1,
                    work_start TEXT DEFAULT '09:00',
                    work_end TEXT DEFAULT '18:00',
                    FOREIGN KEY (master_id) REFERENCES masters(id),
                    UNIQUE(master_id, day_of_week)
                )
            """)

            # Выходные дни мастеров
            await db.execute("""
                CREATE TABLE IF NOT EXISTS master_days_off (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    master_id INTEGER NOT NULL,
                    date DATE NOT NULL,
                    reason TEXT,
                    FOREIGN KEY (master_id) REFERENCES masters(id),
                    UNIQUE(master_id, date)
                )
            """)

            # Услуги
            await db.execute("""
                CREATE TABLE IF NOT EXISTS services (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    salon_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    duration INTEGER NOT NULL,
                    price REAL NOT NULL,
                    is_active BOOLEAN DEFAULT 1,
                    FOREIGN KEY (salon_id) REFERENCES salons(id)
                )
            """)

            # Записи
            await db.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_telegram_id INTEGER NOT NULL,
                    client_name TEXT NOT NULL,
                    client_phone TEXT NOT NULL,
                    master_id INTEGER NOT NULL,
                    service_id INTEGER NOT NULL,
                    booking_datetime TIMESTAMP NOT NULL,
                    status TEXT DEFAULT 'pending',
                    reminder_sent BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (master_id) REFERENCES masters(id),
                    FOREIGN KEY (service_id) REFERENCES services(id)
                )
            """)

            # Запросы на регистрацию мастеров
            await db.execute("""
                CREATE TABLE IF NOT EXISTS registration_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    full_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    master_id INTEGER,
                    salon_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP,
                    FOREIGN KEY (master_id) REFERENCES masters(id),
                    FOREIGN KEY (salon_id) REFERENCES salons(id)
                )
            """)

            # Владельцы салонов (администраторы)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS salon_owners (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    salon_id INTEGER NOT NULL,
                    telegram_id INTEGER NOT NULL,
                    name TEXT,
                    phone TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (salon_id) REFERENCES salons(id),
                    UNIQUE(salon_id, telegram_id)
                )
            """)

            # Индексы для оптимизации
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_bookings_master_date 
                ON bookings(master_id, booking_datetime)
            """)

            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_bookings_client 
                ON bookings(client_telegram_id)
            """)

            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_bookings_status 
                ON bookings(status)
            """)

            # Уникальный индекс для предотвращения двойных записей
            await db.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_bookings_unique_slot 
                ON bookings(master_id, booking_datetime)
                WHERE status NOT IN ('cancelled', 'rejected')
            """)

            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_masters_telegram 
                ON masters(telegram_id)
            """)

            await db.commit()

    # ============ САЛОНЫ ============

    async def get_active_salons(self) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                    "SELECT * FROM salons WHERE is_active = 1 ORDER BY name"
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    # ============ УСЛУГИ ============

    async def get_services_by_salon(self, salon_id: int) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                    "SELECT * FROM services WHERE salon_id = ? AND is_active = 1 ORDER BY name",
                    (salon_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_service(self, service_id: int) -> Optional[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                    "SELECT * FROM services WHERE id = ?",
                    (service_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    # ============ МАСТЕРА ============

    async def get_masters_by_salon(self, salon_id: int) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                    "SELECT * FROM masters WHERE salon_id = ? AND is_active = 1 ORDER BY name",
                    (salon_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_master(self, master_id: int) -> Optional[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                    "SELECT * FROM masters WHERE id = ?",
                    (master_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def is_master(self, telegram_id: int) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                    "SELECT id FROM masters WHERE telegram_id = ?",
                    (telegram_id,)
            ) as cursor:
                result = await cursor.fetchone()
                return result is not None

    async def is_master_working_on_date(self, master_id: int, date: str) -> bool:
        """Проверка, работает ли мастер в этот день"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем выходные
            async with db.execute(
                    "SELECT id FROM master_days_off WHERE master_id = ? AND date = ?",
                    (master_id, date)
            ) as cursor:
                if await cursor.fetchone():
                    return False

            # Проверяем день недели (0 = понедельник)
            date_obj = datetime.strptime(date, '%Y-%m-%d')
            day_of_week = date_obj.weekday()

            async with db.execute("""
                SELECT is_working FROM master_schedule 
                WHERE master_id = ? AND day_of_week = ?
            """, (master_id, day_of_week)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return bool(row[0])

            # По умолчанию работает (если нет в расписании)
            return True

    async def get_available_time_slots(self, master_id: int, date: str, service_duration: int) -> List[str]:
        """Получить свободные слоты на дату с учетом длительности услуги"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row

            # Проверяем, работает ли мастер в этот день
            if not await self.is_master_working_on_date(master_id, date):
                return []

            # Получаем график работы мастера
            master = await self.get_master(master_id)
            work_start = master['work_start']
            work_end = master['work_end']

            # Получаем занятые слоты
            async with db.execute("""
                SELECT booking_datetime, s.duration
                FROM bookings b
                JOIN services s ON b.service_id = s.id
                WHERE b.master_id = ? 
                AND DATE(b.booking_datetime) = ?
                AND b.status NOT IN ('cancelled', 'completed')
                ORDER BY booking_datetime
            """, (master_id, date)) as cursor:
                bookings = [dict(row) for row in await cursor.fetchall()]

            # Генерируем все возможные слоты
            start_time = datetime.strptime(f"{date} {work_start}", '%Y-%m-%d %H:%M')
            end_time = datetime.strptime(f"{date} {work_end}", '%Y-%m-%d %H:%M')

            available_slots = []
            current_time = start_time

            while current_time + timedelta(minutes=service_duration) <= end_time:
                slot_end = current_time + timedelta(minutes=service_duration)

                # Проверяем, не конфликтует ли слот с существующими записями
                is_available = True
                for booking in bookings:
                    booking_start = datetime.strptime(booking['booking_datetime'], '%Y-%m-%d %H:%M:%S')
                    booking_end = booking_start + timedelta(minutes=booking['duration'])

                    # Проверка пересечения интервалов
                    if not (slot_end <= booking_start or current_time >= booking_end):
                        is_available = False
                        break

                if is_available:
                    available_slots.append(current_time.strftime('%H:%M'))

                current_time += timedelta(minutes=30)  # Слоты каждые 30 минут

            return available_slots

    async def is_slot_available(self, master_id: int, booking_datetime: str, service_duration: int) -> bool:
        """Проверка доступности конкретного временного слота"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row

            # Конвертируем в datetime
            slot_start = datetime.strptime(booking_datetime, '%Y-%m-%d %H:%M:%S')
            slot_end = slot_start + timedelta(minutes=service_duration)

            # Получаем все записи мастера на этот день
            date = slot_start.strftime('%Y-%m-%d')
            async with db.execute("""
                SELECT booking_datetime, s.duration
                FROM bookings b
                JOIN services s ON b.service_id = s.id
                WHERE b.master_id = ? 
                AND DATE(b.booking_datetime) = ?
                AND b.status NOT IN ('cancelled', 'completed')
            """, (master_id, date)) as cursor:
                bookings = [dict(row) for row in await cursor.fetchall()]

            # Проверяем пересечения
            for booking in bookings:
                booking_start = datetime.strptime(booking['booking_datetime'], '%Y-%m-%d %H:%M:%S')
                booking_end = booking_start + timedelta(minutes=booking['duration'])

                # Если интервалы пересекаются - слот занят
                if not (slot_end <= booking_start or slot_start >= booking_end):
                    return False

            return True

    async def get_salon_masters(self, salon_id: int, include_inactive: bool = False) -> List[Dict]:
        """Получить всех мастеров салона"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row

            query = "SELECT * FROM masters WHERE salon_id = ?"
            if not include_inactive:
                query += " AND is_active = 1"
            query += " ORDER BY name"

            async with db.execute(query, (salon_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def add_master(self, salon_id: int, name: str, specialization: str,
                         work_start: str = '09:00', work_end: str = '18:00') -> int:
        """Добавить нового мастера в салон"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO masters (salon_id, name, specialization, work_start, work_end)
                VALUES (?, ?, ?, ?, ?)
            """, (salon_id, name, specialization, work_start, work_end))
            await db.commit()
            return cursor.lastrowid

    async def get_masters_without_telegram(self, salon_id: int) -> List[Dict]:
        """Получить мастеров без привязанного Telegram"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT * FROM masters 
                WHERE salon_id = ? AND telegram_id IS NULL AND is_active = 1
                ORDER BY name
            """, (salon_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    # ============ ЗАПИСИ ============

    async def create_booking(self, booking_data: Dict) -> Optional[int]:
        async with aiosqlite.connect(self.db_path) as db:
            try:
                cursor = await db.execute("""
                    INSERT INTO bookings 
                    (client_telegram_id, client_name, client_phone, master_id, 
                     service_id, booking_datetime, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    booking_data['client_telegram_id'],
                    booking_data['client_name'],
                    booking_data['client_phone'],
                    booking_data['master_id'],
                    booking_data['service_id'],
                    booking_data['booking_datetime'],
                    'pending'
                ))
                await db.commit()
                return cursor.lastrowid
            except aiosqlite.IntegrityError:
                return None

    async def get_client_bookings(self, telegram_id: int) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT b.*, m.name as master_name, s.name as service_name, 
                       sa.name as salon_name
                FROM bookings b
                JOIN masters m ON b.master_id = m.id
                JOIN services s ON b.service_id = s.id
                JOIN salons sa ON m.salon_id = sa.id
                WHERE b.client_telegram_id = ? 
                AND b.status NOT IN ('cancelled', 'completed')
                AND b.booking_datetime >= datetime('now')
                ORDER BY b.booking_datetime ASC
            """, (telegram_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_master_upcoming_bookings(self, telegram_id: int) -> List[Dict]:
        """Получить все предстоящие записи мастера"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT b.*, s.name as service_name, s.duration, s.price
                FROM bookings b
                JOIN masters m ON b.master_id = m.id
                JOIN services s ON b.service_id = s.id
                WHERE m.telegram_id = ?
                AND b.booking_datetime >= datetime('now')
                AND b.status NOT IN ('cancelled', 'completed')
                ORDER BY b.booking_datetime ASC
            """, (telegram_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_master_bookings_today(self, telegram_id: int) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT b.*, s.name as service_name, s.duration, s.price
                FROM bookings b
                JOIN masters m ON b.master_id = m.id
                JOIN services s ON b.service_id = s.id
                WHERE m.telegram_id = ? 
                AND DATE(b.booking_datetime) = DATE('now')
                AND b.status != 'cancelled'
                ORDER BY b.booking_datetime
            """, (telegram_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_booking(self, booking_id: int) -> Optional[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT b.*, m.name as master_name, s.name as service_name
                FROM bookings b
                JOIN masters m ON b.master_id = m.id
                JOIN services s ON b.service_id = s.id
                WHERE b.id = ?
            """, (booking_id,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def cancel_booking(self, booking_id: int) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE bookings SET status = 'cancelled' WHERE id = ?",
                (booking_id,)
            )
            await db.commit()
            return True

    async def can_cancel_booking(self, booking_id: int) -> tuple[bool, str]:
        """Проверка возможности отмены записи (за 3 часа)"""
        booking = await self.get_booking(booking_id)
        if not booking:
            return False, "Запись не найдена"

        booking_time = datetime.strptime(booking['booking_datetime'], '%Y-%m-%d %H:%M:%S')
        now = datetime.now()

        hours_until = (booking_time - now).total_seconds() / 3600

        if hours_until < 3:
            return False, f"Отменить можно не позднее чем за 3 часа. До записи осталось {hours_until:.1f}ч"

        return True, "OK"

    # ============ ЗАПРОСЫ НА РЕГИСТРАЦИЮ ============

    async def create_registration_request(self, telegram_id: int, full_name: str, phone: str) -> int:
        """Создать запрос на регистрацию"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, нет ли уже активного запроса
            async with db.execute(
                    "SELECT id FROM registration_requests WHERE telegram_id = ? AND status = 'pending'",
                    (telegram_id,)
            ) as cursor:
                if await cursor.fetchone():
                    return 0  # Уже есть активный запрос

            cursor = await db.execute("""
                INSERT INTO registration_requests (telegram_id, full_name, phone)
                VALUES (?, ?, ?)
            """, (telegram_id, full_name, phone))
            await db.commit()
            return cursor.lastrowid

    async def get_pending_requests(self, salon_id: int) -> List[Dict]:
        """Получить ожидающие запросы для салона"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT * FROM registration_requests
                WHERE status = 'pending'
                ORDER BY created_at ASC
            """) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_registration_request(self, request_id: int) -> Optional[Dict]:
        """Получить запрос по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                    "SELECT * FROM registration_requests WHERE id = ?",
                    (request_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def approve_registration_request(self, request_id: int, master_id: int, salon_id: int) -> bool:
        """Одобрить запрос на регистрацию"""
        async with aiosqlite.connect(self.db_path) as db:
            # Получаем запрос
            request = await self.get_registration_request(request_id)
            if not request or request['status'] != 'pending':
                return False

            # Обновляем мастера
            await db.execute(
                "UPDATE masters SET telegram_id = ? WHERE id = ?",
                (request['telegram_id'], master_id)
            )

            # Обновляем запрос
            await db.execute("""
                UPDATE registration_requests 
                SET status = 'approved', master_id = ?, salon_id = ?, processed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (master_id, salon_id, request_id))

            await db.commit()
            return True

    async def reject_registration_request(self, request_id: int) -> bool:
        """Отклонить запрос на регистрацию"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE registration_requests 
                SET status = 'rejected', processed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (request_id,))
            await db.commit()
            return True

    # ============ ВЛАДЕЛЬЦЫ САЛОНОВ ============

    async def is_salon_owner(self, telegram_id: int) -> Optional[int]:
        """Проверить, является ли пользователь владельцем салона"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                    "SELECT salon_id FROM salon_owners WHERE telegram_id = ? AND is_active = 1",
                    (telegram_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return row[0] if row else None

    async def get_salon_by_owner(self, telegram_id: int) -> Optional[Dict]:
        """Получить салон по владельцу"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT s.* FROM salons s
                JOIN salon_owners so ON s.id = so.salon_id
                WHERE so.telegram_id = ? AND so.is_active = 1
            """, (telegram_id,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def add_salon_owner(self, salon_id: int, telegram_id: int, name: str, phone: str) -> bool:
        """Добавить владельца салона"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute("""
                    INSERT INTO salon_owners (salon_id, telegram_id, name, phone)
                    VALUES (?, ?, ?, ?)
                """, (salon_id, telegram_id, name, phone))
                await db.commit()
                return True
            except:
                return False

    async def get_client_saved_data(self, telegram_id: int) -> Optional[Dict]:
        """Получить сохранённые имя и телефон клиента из последней записи"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                    "SELECT client_name, client_phone FROM bookings WHERE client_telegram_id = ? ORDER BY created_at DESC LIMIT 1",
                    (telegram_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    return {'name': row[0], 'phone': row[1]}
                return None

    async def get_owner_salon_ids(self, telegram_id: int) -> List[int]:
        """Получить список всех салонов, которыми владеет пользователь"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                    "SELECT salon_id FROM salon_owners WHERE telegram_id = ? AND is_active = 1",
                    (telegram_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [row[0] for row in rows]