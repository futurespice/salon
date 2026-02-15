import asyncio
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from aiogram import Bot
import aiosqlite


class NotificationService:
    def __init__(self, bot: Bot, db):
        self.bot = bot
        self.db = db
        self.scheduler = AsyncIOScheduler()

    async def check_reminders(self):
        """Проверка и отправка напоминаний"""
        now = datetime.now()
        tomorrow = now + timedelta(hours=24)

        async with aiosqlite.connect(self.db.db_path) as conn:
            # Напоминания за 24 часа
            conn.row_factory = aiosqlite.Row
            async with conn.execute("""
                SELECT b.*, s.name as service_name, m.name as master_name, sa.name as salon_name
                FROM bookings b
                JOIN services s ON b.service_id = s.id
                JOIN masters m ON b.master_id = m.id
                JOIN salons sa ON m.salon_id = sa.id
                WHERE b.status = 'confirmed'
                AND b.reminder_sent = 0
                AND datetime(b.booking_datetime) BETWEEN ? AND ?
            """, (now.isoformat(), tomorrow.isoformat())) as cursor:
                bookings = [dict(row) async for row in cursor]

            for booking in bookings:
                try:
                    message = (
                        f"⏰ *Напоминание о записи*\n\n"
                        f"У вас запись завтра:\n"
                        f"🕐 {booking['booking_datetime']}\n"
                        f"💇 {booking['service_name']}\n"
                        f"👤 Мастер: {booking['master_name']}\n"
                        f"🏢 {booking['salon_name']}\n\n"
                        f"Ждем вас!"
                    )

                    await self.bot.send_message(
                        booking['client_telegram_id'],
                        message,
                        parse_mode="Markdown"
                    )

                    # Помечаем напоминание как отправленное
                    await conn.execute(
                        "UPDATE bookings SET reminder_sent = 1 WHERE id = ?",
                        (booking['id'],)
                    )
                    await conn.commit()

                except Exception as e:
                    print(f"Error sending reminder for booking {booking['id']}: {e}")

                await asyncio.sleep(1)  # Задержка между отправками

    def start(self):
        """Запуск планировщика"""
        # Проверка каждый час
        self.scheduler.add_job(
            self.check_reminders,
            trigger=IntervalTrigger(hours=1),
            id='check_reminders',
            replace_existing=True
        )
        self.scheduler.start()

    def stop(self):
        """Остановка планировщика"""
        self.scheduler.shutdown()