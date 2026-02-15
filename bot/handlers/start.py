from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from bot.keyboards.client import main_menu_kb
from bot.keyboards.master import master_menu_kb
from bot.database import Database

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db: Database):
    """Обработчик команды /start"""
    await state.clear()

    # Проверяем, является ли пользователь мастером
    is_master = await db.is_master(message.from_user.id)

    # Проверяем, является ли владельцем салона
    is_owner = await db.is_salon_owner(message.from_user.id)

    if is_master:
        await message.answer(
            f"👋 Здравствуйте, мастер!\n\n"
            f"Доступные команды:\n"
            f"/today - Записи на сегодня\n"
            f"/calendar - Календарь записей\n"
            f"/help - Помощь",
            reply_markup=master_menu_kb()
        )
    elif is_owner:
        await message.answer(
            f"👋 Здравствуйте, администратор!\n\n"
            f"Доступные команды:\n"
            f"/admin - Админ-панель\n"
            f"/help - Помощь"
        )
    else:
        await message.answer(
            f"👋 Добро пожаловать в Beauty Bot!\n\n"
            f"Я помогу вам записаться к мастеру.\n"
            f"Выберите действие из меню ниже:",
            reply_markup=main_menu_kb()
        )


@router.message(F.text == "❓ Помощь")
@router.message(Command("help"))
async def cmd_help(message: Message, db: Database):
    """Помощь"""
    is_master = await db.is_master(message.from_user.id)
    is_owner = await db.is_salon_owner(message.from_user.id)

    if is_master:
        help_text = """
👔 *Помощь для мастера:*

📅 *Команды:*
/today - Записи на сегодня
/calendar - Календарь на неделю
/manage <ID> - Управление записью

🔔 *Уведомления:*
Вы получите уведомление о каждой новой записи.

📊 *Статистика:*
Просматривайте статистику за месяц через меню.
        """
    elif is_owner:
        help_text = """
👔 *Помощь для администратора:*

📋 *Команды:*
/admin - Админ-панель

🔑 *Регистрация мастеров:*
1. Создайте код активации в админ-панели
2. Отправьте код мастеру
3. Мастер использует /register для регистрации

📊 *Управление:*
Просматривайте список мастеров и коды активации.
        """
    else:
        help_text = """
🔹 *Как записаться:*
1. Нажмите "📅 Записаться"
2. Выберите салон и услугу
3. Выберите мастера
4. Выберите удобное время
5. Введите номер телефона
6. Подтвердите запись

🔹 *Мои записи:*
Здесь вы можете посмотреть свои активные записи и отменить их при необходимости (не позднее чем за 3 часа).

⏰ *Напоминания:*
Вы получите напоминание за 24 часа до визита.

❓ Если у вас возникли вопросы, обратитесь к администратору салона.
        """

    await message.answer(help_text, parse_mode="Markdown")