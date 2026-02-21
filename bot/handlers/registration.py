from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.database import Database
from bot.utils.phone import format_phone, normalize_phone

router = Router()


class RegistrationStates(StatesGroup):
    entering_name = State()
    entering_phone = State()


@router.message(Command("register"))
async def start_registration(message: Message, state: FSMContext, db: Database):
    """Начало регистрации мастера"""

    if await db.is_master(message.from_user.id):
        await message.answer("✅ Вы уже зарегистрированы как мастер!")
        return

    await message.answer(
        "👋 Регистрация мастера\n\n"
        "Введите ваше полное имя:"
    )
    await state.set_state(RegistrationStates.entering_name)


@router.message(RegistrationStates.entering_name)
async def process_name(message: Message, state: FSMContext):
    """Ввод имени мастера"""
    name = message.text.strip()

    if len(name) < 2:
        await message.answer("❌ Имя слишком короткое. Введите полное имя:")
        return

    await state.update_data(full_name=name)
    await message.answer(
        f"👤 {name}\n\n"
        f"📱 Введите номер телефона:\n"
        f"Например: 0555 123 456"
    )
    await state.set_state(RegistrationStates.entering_phone)


@router.message(RegistrationStates.entering_phone)
async def process_phone(message: Message, state: FSMContext, db: Database):
    """Обработка номера телефона"""
    phone_raw = message.text.strip()
    phone = normalize_phone(phone_raw)

    if not phone:
        await message.answer(
            "❌ Неверный номер.\n"
            "Введите в любом формате:\n"
            "0555 123 456 или 555123456 или +996555123456"
        )
        return

    data = await state.get_data()
    full_name = data['full_name']

    # Создаем запрос на регистрацию
    request_id = await db.create_registration_request(
        telegram_id=message.from_user.id,
        full_name=full_name,
        phone=phone
    )

    if request_id == 0:
        await message.answer(
            "⏳ У вас уже есть активный запрос на регистрацию.\n"
            "Дождитесь ответа от администратора."
        )
        await state.clear()
        return

    await message.answer(
        f"✅ Запрос отправлен!\n\n"
        f"👤 {full_name}\n"
        f"📱 {format_phone(phone)}\n\n"
        f"Администратор рассмотрит ваш запрос.\n"
        f"Вы получите уведомление."
    )

    # Уведомляем всех владельцев салонов
    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute("SELECT telegram_id FROM salon_owners WHERE is_active = 1") as cursor:
            owners = await cursor.fetchall()

    for owner in owners:
        try:
            await message.bot.send_message(
                owner['telegram_id'],
                f"🔔 *Новый запрос на регистрацию!*\n\n"
                f"👤 {full_name}\n"
                f"📱 {format_phone(phone)}\n\n"
                f"Откройте /admin для просмотра",
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"Failed to notify owner: {e}")

    await state.clear()
