from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def master_menu_kb() -> ReplyKeyboardMarkup:
    """Главное меню мастера"""
    kb = ReplyKeyboardBuilder()
    kb.button(text="📅 Сегодня")
    kb.button(text="📆 Календарь")
    kb.button(text="📊 Статистика")
    kb.button(text="⚙️ Настройки")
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