from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from datetime import datetime

from bot.database import Database
from bot.keyboards.admin import (
    admin_menu_kb, requests_list_kb, request_actions_kb,
    select_master_position_kb, masters_list_kb,
    bookings_filter_kb, bookings_list_kb, booking_manage_kb
)

router = Router()


@router.message(Command("admin"))
async def admin_panel(message: Message, db: Database):
    """Админ-панель владельца салона"""
    salon_id = await db.is_salon_owner(message.from_user.id)

    if not salon_id:
        await message.answer("⛔ У вас нет доступа к админ-панели.")
        return

    salon = await db.get_salon_by_owner(message.from_user.id)
    masters = await db.get_salon_masters(salon_id, include_inactive=False)

    registered = sum(1 for m in masters if m['telegram_id'])
    total = len(masters)

    # Получаем количество ожидающих запросов
    pending_requests = await db.get_pending_requests(salon_id)
    pending_count = len(pending_requests)

    # Получаем количество ожидающих записей
    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute("""
            SELECT COUNT(*) FROM bookings b
            JOIN masters m ON b.master_id = m.id
            WHERE m.salon_id = ? AND b.status = 'pending'
        """, (salon_id,)) as cursor:
            pending_bookings = (await cursor.fetchone())[0]

    await message.answer(
        f"👔 *Админ-панель*\n\n"
        f"🏢 Салон: {salon['name']}\n"
        f"📍 {salon['address']}\n"
        f"📞 {salon['phone']}\n\n"
        f"👥 Мастеров: {registered}/{total} зарегистрировано\n"
        f"📨 Новых запросов: {pending_count}\n"
        f"⏳ Записей на подтверждение: {pending_bookings}\n\n"
        f"Выберите действие:",
        parse_mode="Markdown",
        reply_markup=admin_menu_kb()
    )


# ============ УПРАВЛЕНИЕ ЗАПИСЯМИ ============

@router.callback_query(F.data == "admin_view_bookings")
async def view_bookings_menu(callback: CallbackQuery, db: Database):
    """Меню просмотра записей"""
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    await callback.message.edit_text(
        "📋 *Записи клиентов*\n\n"
        "Выберите фильтр:",
        parse_mode="Markdown",
        reply_markup=bookings_filter_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("bookings_"))
async def view_bookings_filtered(callback: CallbackQuery, db: Database):
    """Просмотр записей с фильтром"""
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    # Получаем ВСЕ салоны владельца
    salon_ids = await db.get_owner_salon_ids(callback.from_user.id)

    filter_type = callback.data.split("_")[1]

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row

        # Формируем плейсхолдеры для IN (?, ?, ?)
        placeholders = ','.join('?' * len(salon_ids))

        if filter_type == "pending":
            query = f"""
                SELECT b.*, m.name as master_name, s.name as service_name, sa.name as salon_name
                FROM bookings b
                JOIN masters m ON b.master_id = m.id
                JOIN services s ON b.service_id = s.id
                JOIN salons sa ON m.salon_id = sa.id
                WHERE m.salon_id IN ({placeholders}) AND b.status = 'pending'
                ORDER BY b.booking_datetime ASC
            """
            title = "⏳ Ожидающие подтверждения"
        elif filter_type == "confirmed":
            query = f"""
                SELECT b.*, m.name as master_name, s.name as service_name, sa.name as salon_name
                FROM bookings b
                JOIN masters m ON b.master_id = m.id
                JOIN services s ON b.service_id = s.id
                JOIN salons sa ON m.salon_id = sa.id
                WHERE m.salon_id IN ({placeholders}) AND b.status = 'confirmed'
                ORDER BY b.booking_datetime ASC
            """
            title = "✅ Подтвержденные записи"
        elif filter_type == "today":
            query = f"""
                SELECT b.*, m.name as master_name, s.name as service_name, sa.name as salon_name
                FROM bookings b
                JOIN masters m ON b.master_id = m.id
                JOIN services s ON b.service_id = s.id
                JOIN salons sa ON m.salon_id = sa.id
                WHERE m.salon_id IN ({placeholders})
                AND DATE(b.booking_datetime) = DATE('now')
                AND b.status != 'cancelled'
                ORDER BY b.booking_datetime ASC
            """
            title = "📅 Записи на сегодня"
        else:  # all
            query = f"""
                SELECT b.*, m.name as master_name, s.name as service_name, sa.name as salon_name
                FROM bookings b
                JOIN masters m ON b.master_id = m.id
                JOIN services s ON b.service_id = s.id
                JOIN salons sa ON m.salon_id = sa.id
                WHERE m.salon_id IN ({placeholders})
                AND b.status NOT IN ('cancelled', 'completed')
                AND b.booking_datetime >= datetime('now')
                ORDER BY b.booking_datetime ASC
            """
            title = "📆 Все активные записи"

        async with conn.execute(query, tuple(salon_ids)) as cursor:
            bookings = [dict(row) async for row in cursor]

    if not bookings:
        text = f"{title}\n\nНет записей"
    else:
        text = f"{title}\n\nВсего: {len(bookings)}"

    await callback.message.edit_text(
        text,
        reply_markup=bookings_list_kb(bookings)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_booking_"))
async def view_booking_detail(callback: CallbackQuery, db: Database):
    """Детали записи"""
    booking_id = int(callback.data.split("_")[2])

    # Проверяем доступ к любому салону
    salon_ids = await db.get_owner_salon_ids(callback.from_user.id)

    if not salon_ids:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        placeholders = ','.join('?' * len(salon_ids))
        async with conn.execute(f"""
            SELECT b.*, m.name as master_name, s.name as service_name, s.price, sa.name as salon_name
            FROM bookings b
            JOIN masters m ON b.master_id = m.id
            JOIN services s ON b.service_id = s.id
            JOIN salons sa ON m.salon_id = sa.id
            WHERE b.id = ? AND m.salon_id IN ({placeholders})
        """, (booking_id, *salon_ids)) as cursor:
            booking = await cursor.fetchone()

    if not booking:
        await callback.answer("Запись не найдена", show_alert=True)
        return

    booking = dict(booking)

    status_text = {
        'pending': '⏳ Ожидает подтверждения',
        'confirmed': '✅ Подтверждена',
        'cancelled': '❌ Отменена',
        'completed': '✔️ Завершена'
    }.get(booking['status'], booking['status'])

    text = f"📋 *Запись #{booking['id']}*\n\n"
    text += f"🏢 Салон: {booking['salon_name']}\n"
    text += f"👤 Клиент: {booking['client_name']}\n"
    text += f"📱 Телефон: {booking['client_phone']}\n"
    text += f"💇 Услуга: {booking['service_name']}\n"
    text += f"💰 Стоимость: {int(booking['price'])} сом\n"
    text += f"👨‍💼 Мастер: {booking['master_name']}\n"
    text += f"🕐 Время: {booking['booking_datetime']}\n"
    text += f"📊 Статус: {status_text}\n"
    text += f"📅 Создана: {booking['created_at'][:16]}\n"

    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=booking_manage_kb(booking_id, booking['status'])
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_confirm_booking_"))
async def confirm_booking_admin(callback: CallbackQuery, db: Database):
    """Подтверждение записи администратором"""
    booking_id = int(callback.data.split("_")[3])
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        # Проверяем принадлежность записи к салону
        async with conn.execute("""
            SELECT b.client_telegram_id, b.booking_datetime, s.name as service_name, m.name as master_name
            FROM bookings b
            JOIN masters m ON b.master_id = m.id
            JOIN services s ON b.service_id = s.id
            WHERE b.id = ? AND m.salon_id = ?
        """, (booking_id, salon_id)) as cursor:
            booking = await cursor.fetchone()

        if not booking:
            await callback.answer("Запись не найдена", show_alert=True)
            return

        # Обновляем статус
        await conn.execute(
            "UPDATE bookings SET status = 'confirmed' WHERE id = ?",
            (booking_id,)
        )
        await conn.commit()

    await callback.message.edit_text(
        f"✅ Запись #{booking_id} подтверждена!"
    )

    # Уведомляем клиента
    try:
        await callback.bot.send_message(
            booking[0],  # client_telegram_id
            f"✅ *Ваша запись подтверждена!*\n\n"
            f"💇 Услуга: {booking[2]}\n"
            f"👨‍💼 Мастер: {booking[3]}\n"
            f"🕐 Время: {booking[1]}\n\n"
            f"Ждем вас!",
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Failed to notify client: {e}")

    await callback.answer("Запись подтверждена!", show_alert=True)


@router.callback_query(F.data.startswith("admin_cancel_booking_"))
async def cancel_booking_admin(callback: CallbackQuery, db: Database):
    """Отмена записи администратором"""
    booking_id = int(callback.data.split("_")[3])
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute("""
            SELECT b.client_telegram_id
            FROM bookings b
            JOIN masters m ON b.master_id = m.id
            WHERE b.id = ? AND m.salon_id = ?
        """, (booking_id, salon_id)) as cursor:
            booking = await cursor.fetchone()

        if not booking:
            await callback.answer("Запись не найдена", show_alert=True)
            return

        await conn.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE id = ?",
            (booking_id,)
        )
        await conn.commit()

    await callback.message.edit_text(
        f"❌ Запись #{booking_id} отменена"
    )

    # Уведомляем клиента
    try:
        await callback.bot.send_message(
            booking[0],
            f"❌ К сожалению, ваша запись #{booking_id} была отменена.\n\n"
            f"Пожалуйста, выберите другое время или обратитесь к администратору."
        )
    except Exception as e:
        print(f"Failed to notify client: {e}")

    await callback.answer("Запись отменена")


@router.callback_query(F.data.startswith("admin_complete_booking_"))
async def complete_booking_admin(callback: CallbackQuery, db: Database):
    """Завершение записи администратором"""
    booking_id = int(callback.data.split("_")[3])
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute("""
            SELECT 1 FROM bookings b
            JOIN masters m ON b.master_id = m.id
            WHERE b.id = ? AND m.salon_id = ?
        """, (booking_id, salon_id)) as cursor:
            if not await cursor.fetchone():
                await callback.answer("Запись не найдена", show_alert=True)
                return

        await conn.execute(
            "UPDATE bookings SET status = 'completed' WHERE id = ?",
            (booking_id,)
        )
        await conn.commit()

    await callback.message.edit_text(
        f"✔️ Запись #{booking_id} завершена!"
    )
    await callback.answer("Запись завершена")


# ============ ОСТАЛЬНЫЕ ФУНКЦИИ (без изменений) ============

@router.callback_query(F.data == "admin_view_requests")
async def view_requests(callback: CallbackQuery, db: Database):
    """Просмотр запросов на регистрацию"""
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    requests = await db.get_pending_requests(salon_id)

    if not requests:
        await callback.message.edit_text(
            "📨 *Запросы на регистрацию*\n\n"
            "✅ Нет новых запросов",
            parse_mode="Markdown",
            reply_markup=requests_list_kb([], salon_id)
        )
        await callback.answer()
        return

    text = f"📨 *Запросы на регистрацию ({len(requests)})*\n\n"
    text += "Выберите запрос для просмотра:"

    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=requests_list_kb(requests, salon_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_request_"))
async def view_request_detail(callback: CallbackQuery, db: Database):
    """Детали запроса"""
    request_id = int(callback.data.split("_")[2])
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    request = await db.get_registration_request(request_id)

    if not request:
        await callback.answer("Запрос не найден", show_alert=True)
        return

    text = f"📋 *Запрос на регистрацию*\n\n"
    text += f"👤 Имя: {request['full_name']}\n"
    text += f"📱 Телефон: {request['phone']}\n"
    text += f"🆔 Telegram ID: {request['telegram_id']}\n"
    text += f"📅 Дата запроса: {request['created_at'][:16]}\n\n"
    text += "Что делать с этим запросом?"

    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=request_actions_kb(request_id, salon_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("approve_request_"))
async def approve_request(callback: CallbackQuery, db: Database):
    """Одобрение запроса - выбор должности"""
    request_id = int(callback.data.split("_")[2])
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    # Получаем мастеров без telegram_id
    masters = await db.get_masters_without_telegram(salon_id)

    if not masters:
        await callback.answer(
            "❌ Нет свободных должностей для мастеров.\n"
            "Сначала добавьте должности в базу данных.",
            show_alert=True
        )
        return

    await callback.message.edit_text(
        "Выберите должность для нового мастера:",
        reply_markup=select_master_position_kb(masters, request_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("assign_master_"))
async def assign_master_position(callback: CallbackQuery, db: Database):
    """Назначение должности мастеру"""
    parts = callback.data.split("_")
    request_id = int(parts[2])
    master_id = int(parts[3])

    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    # Одобряем запрос
    success = await db.approve_registration_request(request_id, master_id, salon_id)

    if not success:
        await callback.answer("❌ Ошибка при одобрении запроса", show_alert=True)
        return

    # Получаем данные
    request = await db.get_registration_request(request_id)
    master = await db.get_master(master_id)

    await callback.message.edit_text(
        f"✅ Запрос одобрен!\n\n"
        f"👤 {request['full_name']} назначен на должность:\n"
        f"💼 {master['name']} - {master['specialization']}"
    )

    # Уведомляем мастера
    try:
        await callback.bot.send_message(
            request['telegram_id'],
            f"🎉 *Ваш запрос одобрен!*\n\n"
            f"Вы зарегистрированы как:\n"
            f"💼 {master['name']}\n"
            f"📋 {master['specialization']}\n\n"
            f"Теперь вам доступны команды:\n"
            f"/today - Записи на сегодня\n"
            f"/calendar - Календарь записей",
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Failed to notify master: {e}")

    await callback.answer("Мастер успешно зарегистрирован!", show_alert=True)


@router.callback_query(F.data.startswith("reject_request_"))
async def reject_request(callback: CallbackQuery, db: Database):
    """Отклонение запроса"""
    request_id = int(callback.data.split("_")[2])
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    request = await db.get_registration_request(request_id)

    # Отклоняем запрос
    await db.reject_registration_request(request_id)

    await callback.message.edit_text(
        f"❌ Запрос отклонен\n\n"
        f"Пользователь {request['full_name']} будет уведомлен."
    )

    # Уведомляем пользователя
    try:
        await callback.bot.send_message(
            request['telegram_id'],
            f"❌ К сожалению, ваш запрос на регистрацию был отклонен.\n\n"
            f"Если у вас есть вопросы, обратитесь к администратору салона."
        )
    except Exception as e:
        print(f"Failed to notify user: {e}")

    await callback.answer("Запрос отклонен")


@router.callback_query(F.data == "admin_view_masters")
async def view_masters(callback: CallbackQuery, db: Database):
    """Просмотр мастеров салона"""
    salon_id = await db.is_salon_owner(callback.from_user.id)

    if not salon_id:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    masters = await db.get_salon_masters(salon_id, include_inactive=False)

    text = "👥 *Мастера салона:*\n\n"

    for master in masters:
        status = "✅" if master['telegram_id'] else "⏳"
        text += f"{status} *{master['name']}*\n"
        text += f"   💼 {master['specialization']}\n"
        text += f"   🕐 {master['work_start']} - {master['work_end']}\n"

        if not master['telegram_id']:
            text += f"   📝 _Ожидает регистрации_\n"

        text += "\n"

    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=masters_list_kb(masters)
    )
    await callback.answer()


@router.callback_query(F.data == "admin_statistics")
async def admin_statistics(callback: CallbackQuery, db: Database):
    """Статистика салона"""
    salon_ids = await db.get_owner_salon_ids(callback.from_user.id)

    if not salon_ids:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        placeholders = ','.join('?' * len(salon_ids))

        # Статистика за месяц
        async with conn.execute(f"""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) as cancelled,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending
            FROM bookings b
            JOIN masters m ON b.master_id = m.id
            WHERE m.salon_id IN ({placeholders})
            AND strftime('%Y-%m', b.booking_datetime) = strftime('%Y-%m', 'now')
        """, tuple(salon_ids)) as cursor:
            stats = await cursor.fetchone()

    text = f"📊 *Статистика за текущий месяц:*\n\n"
    text += f"📋 Всего записей: {stats[0]}\n"
    text += f"✅ Завершено: {stats[1]}\n"
    text += f"⏳ В ожидании: {stats[3]}\n"
    text += f"❌ Отменено: {stats[2]}\n"

    if stats[0] > 0:
        completion_rate = (stats[1] / stats[0]) * 100
        text += f"\n📈 Процент завершения: {completion_rate:.1f}%"

    await callback.message.edit_text(text, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data == "admin_back")
async def back_to_admin(callback: CallbackQuery, db: Database):
    """Возврат в админ-панель"""
    salon_id = await db.is_salon_owner(callback.from_user.id)
    salon = await db.get_salon_by_owner(callback.from_user.id)
    masters = await db.get_salon_masters(salon_id)

    registered = sum(1 for m in masters if m['telegram_id'])
    total = len(masters)

    pending_requests = await db.get_pending_requests(salon_id)
    pending_count = len(pending_requests)

    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute("""
            SELECT COUNT(*) FROM bookings b
            JOIN masters m ON b.master_id = m.id
            WHERE m.salon_id = ? AND b.status = 'pending'
        """, (salon_id,)) as cursor:
            pending_bookings = (await cursor.fetchone())[0]

    await callback.message.edit_text(
        f"👔 *Админ-панель*\n\n"
        f"🏢 Салон: {salon['name']}\n"
        f"👥 Мастеров: {registered}/{total} зарегистрировано\n"
        f"📨 Новых запросов: {pending_count}\n"
        f"⏳ Записей на подтверждение: {pending_bookings}\n\n"
        f"Выберите действие:",
        parse_mode="Markdown",
        reply_markup=admin_menu_kb()
    )
    await callback.answer()