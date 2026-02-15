from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from datetime import datetime

from bot.keyboards.master import master_menu_kb, booking_actions_kb, calendar_kb
from bot.database import Database

router = Router()


@router.message(Command("today"))
@router.message(F.text == "📅 Сегодня")
async def today_bookings(message: Message, db: Database):
    """Записи на сегодня"""
    if not await db.is_master(message.from_user.id):
        await message.answer("⛔ Эта команда доступна только мастерам.")
        return

    bookings = await db.get_master_bookings_today(message.from_user.id)

    if not bookings:
        await message.answer("📭 На сегодня записей нет.", reply_markup=master_menu_kb())
        return

    text = f"📅 *Записи на {datetime.now().strftime('%d.%m.%Y')}:*\n\n"

    for i, booking in enumerate(bookings, 1):
        time_str = booking['booking_datetime'][11:16]
        text += f"{i}. 🕐 *{time_str}*\n"
        text += f"   👤 {booking['client_name']}\n"
        text += f"   📱 {booking['client_phone']}\n"
        text += f"   💇 {booking['service_name']}\n"
        text += f"   📊 Статус: {booking['status']}\n"
        text += f"   ID: `{booking['id']}`\n\n"

    text += "\n_Используйте /manage <ID> для управления записью_"

    await message.answer(text, parse_mode="Markdown", reply_markup=master_menu_kb())


@router.message(Command("calendar"))
@router.message(F.text == "📆 Календарь")
async def show_calendar(message: Message, db: Database):
    """Календарь записей"""
    if not await db.is_master(message.from_user.id):
        await message.answer("⛔ Эта команда доступна только мастерам.")
        return

    await message.answer(
        "📆 Выберите день для просмотра записей:",
        reply_markup=calendar_kb()
    )


@router.callback_query(F.data.startswith("master_day_"))
async def view_day_bookings(callback: CallbackQuery, db: Database):
    """Просмотр записей на конкретный день"""
    date = callback.data.split("_", 2)[2]

    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute("""
            SELECT b.*, s.name as service_name
            FROM bookings b
            JOIN masters m ON b.master_id = m.id
            JOIN services s ON b.service_id = s.id
            WHERE m.telegram_id = ? 
            AND DATE(b.booking_datetime) = ?
            AND b.status != 'cancelled'
            ORDER BY b.booking_datetime
        """, (callback.from_user.id, date)) as cursor:
            bookings = [dict(row) async for row in cursor]

    if not bookings:
        await callback.message.edit_text(
            f"📭 На {date} записей нет.",
            reply_markup=calendar_kb()
        )
        await callback.answer()
        return

    text = f"📅 *Записи на {date}:*\n\n"

    for i, booking in enumerate(bookings, 1):
        time_str = booking['booking_datetime'][11:16]
        text += f"{i}. 🕐 *{time_str}*\n"
        text += f"   👤 {booking['client_name']}\n"
        text += f"   📱 {booking['client_phone']}\n"
        text += f"   💇 {booking['service_name']}\n"
        text += f"   📊 {booking['status']}\n\n"

    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=calendar_kb())
    await callback.answer()


@router.message(Command("manage"))
async def manage_booking(message: Message, db: Database):
    """Управление записью по ID"""
    if not await db.is_master(message.from_user.id):
        await message.answer("⛔ Эта команда доступна только мастерам.")
        return

    try:
        booking_id = int(message.text.split()[1])
    except (IndexError, ValueError):
        await message.answer("❌ Используйте: /manage <ID записи>")
        return

    # Получаем информацию о записи
    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute("""
            SELECT b.*, m.name as master_name, s.name as service_name
            FROM bookings b
            JOIN masters m ON b.master_id = m.id
            JOIN services s ON b.service_id = s.id
            WHERE b.id = ? AND m.telegram_id = ?
        """, (booking_id, message.from_user.id)) as cursor:
            booking = await cursor.fetchone()

    if not booking:
        await message.answer("❌ Запись не найдена или не принадлежит вам.")
        return

    booking = dict(booking)

    text = f"📋 *Запись #{booking['id']}*\n\n"
    text += f"👤 Клиент: {booking['client_name']}\n"
    text += f"📱 Телефон: {booking['client_phone']}\n"
    text += f"💇 Услуга: {booking['service_name']}\n"
    text += f"🕐 Время: {booking['booking_datetime']}\n"
    text += f"📊 Статус: {booking['status']}\n"

    await message.answer(
        text,
        parse_mode="Markdown",
        reply_markup=booking_actions_kb(booking_id)
    )


@router.callback_query(F.data.startswith("master_confirm_"))
async def confirm_booking(callback: CallbackQuery, db: Database):
    """Подтверждение записи"""
    booking_id = int(callback.data.split("_")[2])

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        # Обновляем статус
        await conn.execute(
            "UPDATE bookings SET status = 'confirmed' WHERE id = ?",
            (booking_id,)
        )

        # Получаем данные клиента для уведомления
        conn.row_factory = aiosqlite.Row
        async with conn.execute(
                "SELECT client_telegram_id, booking_datetime FROM bookings WHERE id = ?",
                (booking_id,)
        ) as cursor:
            booking = await cursor.fetchone()

        await conn.commit()

    await callback.message.edit_text(
        f"✅ Запись #{booking_id} подтверждена!"
    )

    # Уведомляем клиента
    try:
        await callback.bot.send_message(
            booking['client_telegram_id'],
            f"✅ Ваша запись на {booking['booking_datetime']} подтверждена мастером!"
        )
    except:
        pass

    await callback.answer("Запись подтверждена!")


@router.callback_query(F.data.startswith("master_cancel_"))
async def cancel_booking(callback: CallbackQuery, db: Database):
    """Отмена записи мастером"""
    booking_id = int(callback.data.split("_")[2])

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE id = ?",
            (booking_id,)
        )

        conn.row_factory = aiosqlite.Row
        async with conn.execute(
                "SELECT client_telegram_id FROM bookings WHERE id = ?",
                (booking_id,)
        ) as cursor:
            booking = await cursor.fetchone()

        await conn.commit()

    await callback.message.edit_text(
        f"❌ Запись #{booking_id} отменена."
    )

    # Уведомляем клиента
    try:
        await callback.bot.send_message(
            booking['client_telegram_id'],
            f"❌ К сожалению, ваша запись #{booking_id} была отменена мастером. Пожалуйста, выберите другое время."
        )
    except:
        pass

    await callback.answer("Запись отменена!")


@router.callback_query(F.data.startswith("master_complete_"))
async def complete_booking(callback: CallbackQuery, db: Database):
    """Завершение записи"""
    booking_id = int(callback.data.split("_")[2])

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute(
            "UPDATE bookings SET status = 'completed' WHERE id = ?",
            (booking_id,)
        )
        await conn.commit()

    await callback.message.edit_text(
        f"✔️ Запись #{booking_id} завершена!"
    )
    await callback.answer("Запись завершена!")


@router.message(F.text == "📊 Статистика")
async def show_statistics(message: Message, db: Database):
    """Статистика мастера"""
    if not await db.is_master(message.from_user.id):
        await message.answer("⛔ Эта команда доступна только мастерам.")
        return

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        # Статистика за месяц
        async with conn.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) as cancelled
            FROM bookings b
            JOIN masters m ON b.master_id = m.id
            WHERE m.telegram_id = ?
            AND strftime('%Y-%m', b.booking_datetime) = strftime('%Y-%m', 'now')
        """, (message.from_user.id,)) as cursor:
            stats = await cursor.fetchone()

    text = f"📊 *Статистика за текущий месяц:*\n\n"
    text += f"📋 Всего записей: {stats[0]}\n"
    text += f"✅ Завершено: {stats[1]}\n"
    text += f"❌ Отменено: {stats[2]}\n"

    if stats[0] > 0:
        completion_rate = (stats[1] / stats[0]) * 100
        text += f"\n📈 Процент завершения: {completion_rate:.1f}%"

    await message.answer(text, parse_mode="Markdown", reply_markup=master_menu_kb())