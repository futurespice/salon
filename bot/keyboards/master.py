from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def master_menu_kb() -> ReplyKeyboardMarkup:
    """Главное меню мастера"""
    kb = ReplyKeyboardBuilder()
    kb.button(text="📅 Сегодня")
    kb.button(text="📋 Записи")
    kb.button(text="📆 Календарь")
    kb.button(text="📊 Статистика")
    kb.adjust(2, 2)
    return kb.as_markup(resize_keyboard=True)


def booking_actions_kb(booking_id: int) -> InlineKeyboardMarkup:
    """Действия с записью"""
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Подтвердить", callback_data=f"master_confirm_{booking_id}")
    kb.button(text="❌ Отменить", callback_data=f"master_cancel_{booking_id}")
    kb.button(text="✔️ Завершить", callback_data=f"master_complete_{booking_id}")
    kb.adjust(3)
    return kb.as_markup()


def my_bookings_master_kb(bookings: list) -> InlineKeyboardMarkup:
    """Список записей мастера с кнопками для просмотра деталей"""
    kb = InlineKeyboardBuilder()
    for booking in bookings[:15]:
        dt = booking['booking_datetime'][5:16]  # MM-DD HH:MM
        status_emoji = {'pending': '⏳', 'confirmed': '✅'}.get(booking['status'], '❓')
        kb.button(
            text=f"{status_emoji} {dt} — {booking['client_name']}",
            callback_data=f"mview_{booking['id']}"
        )
    kb.adjust(1)
    return kb.as_markup()


def calendar_kb() -> InlineKeyboardMarkup:
    """Календарь на неделю"""
    from datetime import datetime, timedelta

    kb = InlineKeyboardBuilder()
    today = datetime.now()

    days_ru = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

    for i in range(7):
        date = today + timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")

        if i == 0:
            display_text = "Сегодня"
        elif i == 1:
            display_text = "Завтра"
        else:
            day_name = days_ru[date.weekday()]
            display_text = f"{date.strftime('%d.%m')} ({day_name})"

        kb.button(text=display_text, callback_data=f"master_day_{date_str}")

    kb.adjust(1)
    return kb.as_markup()
