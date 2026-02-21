from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_menu_kb() -> InlineKeyboardMarkup:
    """Меню админ-панели"""
    kb = InlineKeyboardBuilder()
    kb.button(text="📨 Запросы на регистрацию", callback_data="admin_view_requests")
    kb.button(text="📋 Записи клиентов", callback_data="admin_view_bookings")
    kb.button(text="👥 Мастера", callback_data="admin_view_masters")
    kb.button(text="📊 Статистика", callback_data="admin_statistics")
    kb.adjust(1)
    return kb.as_markup()


def bookings_filter_kb() -> InlineKeyboardMarkup:
    """Фильтр записей"""
    kb = InlineKeyboardBuilder()
    kb.button(text="⏳ Ожидающие", callback_data="bookings_pending")
    kb.button(text="✅ Подтвержденные", callback_data="bookings_confirmed")
    kb.button(text="📅 Сегодня", callback_data="bookings_today")
    kb.button(text="📆 Все активные", callback_data="bookings_all")
    kb.button(text="◀️ Назад", callback_data="admin_back")
    kb.adjust(2, 2, 1)
    return kb.as_markup()


def bookings_list_kb(bookings: list) -> InlineKeyboardMarkup:
    """Список записей"""
    kb = InlineKeyboardBuilder()

    if not bookings:
        kb.button(text="Нет записей", callback_data="no_bookings")
    else:
        for booking in bookings[:10]:  # Показываем только 10 последних
            status_emoji = {
                'pending': '⏳',
                'confirmed': '✅',
                'cancelled': '❌',
                'completed': '✔️'
            }.get(booking['status'], '❓')

            date_time = booking['booking_datetime'][5:16]  # MM-DD HH:MM
            kb.button(
                text=f"{status_emoji} {date_time} - {booking['client_name']}",
                callback_data=f"admin_booking_{booking['id']}"
            )

    kb.button(text="◀️ Назад", callback_data="admin_view_bookings")
    kb.adjust(1)
    return kb.as_markup()


def booking_manage_kb(booking_id: int, status: str) -> InlineKeyboardMarkup:
    """Управление записью"""
    kb = InlineKeyboardBuilder()

    if status == 'pending':
        kb.button(text="✅ Подтвердить", callback_data=f"admin_confirm_booking_{booking_id}")
        kb.button(text="❌ Отменить", callback_data=f"admin_cancel_booking_{booking_id}")
    elif status == 'confirmed':
        kb.button(text="❌ Отменить", callback_data=f"admin_cancel_booking_{booking_id}")
        kb.button(text="✔️ Завершить", callback_data=f"admin_complete_booking_{booking_id}")

    kb.button(text="◀️ К списку", callback_data="bookings_all")
    kb.adjust(2, 1)
    return kb.as_markup()


def requests_list_kb(requests: list, salon_id: int) -> InlineKeyboardMarkup:
    """Список запросов на регистрацию"""
    kb = InlineKeyboardBuilder()

    if not requests:
        kb.button(text="✅ Нет новых запросов", callback_data="no_requests")
    else:
        for req in requests:
            kb.button(
                text=f"👤 {req['full_name']} - {req['phone']}",
                callback_data=f"admin_request_{req['id']}"
            )

    kb.button(text="◀️ Назад", callback_data="admin_back")
    kb.adjust(1)
    return kb.as_markup()


def request_actions_kb(request_id: int, salon_id: int) -> InlineKeyboardMarkup:
    """Действия с запросом"""
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Одобрить", callback_data=f"approve_request_{request_id}")
    kb.button(text="❌ Отклонить", callback_data=f"reject_request_{request_id}")
    kb.button(text="◀️ Назад", callback_data="admin_view_requests")
    kb.adjust(2, 1)
    return kb.as_markup()


def select_master_position_kb(masters: list, request_id: int) -> InlineKeyboardMarkup:
    """Выбор должности для нового мастера"""
    kb = InlineKeyboardBuilder()

    for master in masters:
        kb.button(
            text=f"{master['name']} - {master['specialization']}",
            callback_data=f"assign_master_{request_id}_{master['id']}"
        )

    kb.button(text="◀️ Назад", callback_data=f"admin_request_{request_id}")
    kb.adjust(1)
    return kb.as_markup()


def masters_list_kb(masters: list) -> InlineKeyboardMarkup:
    """Список мастеров"""
    kb = InlineKeyboardBuilder()
    for master in masters:
        status = "✅" if master['telegram_id'] else "⏳"
        kb.button(
            text=f"{status} {master['name']}",
            callback_data=f"admin_master_{master['id']}"
        )
    kb.button(text="➕ Добавить мастера", callback_data="admin_add_master")
    kb.button(text="◀️ Назад", callback_data="admin_back")
    kb.adjust(1)
    return kb.as_markup()