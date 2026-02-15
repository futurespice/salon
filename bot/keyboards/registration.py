# from aiogram import Router, F
# from aiogram.filters import Command
# from aiogram.types import Message, CallbackQuery
# from aiogram.fsm.context import FSMContext
# from aiogram.fsm.state import State, StatesGroup
#
# from bot.database import Database
#
# router = Router()
#
#
# class RegistrationStates(StatesGroup):
#     entering_phone = State()
#
#
# @router.message(Command("register"))
# async def start_registration(message: Message, state: FSMContext, db: Database):
#     """Начало регистрации мастера"""
#
#     # Проверяем, не зарегистрирован ли уже
#     if await db.is_master(message.from_user.id):
#         await message.answer("✅ Вы уже зарегистрированы как мастер!")
#         return
#
#     await message.answer(
#         "👋 Добро пожаловать в систему регистрации мастеров!\n\n"
#         "Для регистрации введите ваш номер телефона в формате:\n"
#         "+996XXXXXXXXX\n\n"
#         "После отправки ваш запрос будет направлен администратору салона для подтверждения."
#     )
#     await state.set_state(RegistrationStates.entering_phone)
#
#
# @router.message(RegistrationStates.entering_phone)
# async def process_phone(message: Message, state: FSMContext, db: Database):
#     """Обработка номера телефона"""
#     phone = message.text.strip()
#
#     # Валидация телефона
#     if not phone.startswith('+996') or len(phone) != 13:
#         await message.answer(
#             "❌ Неверный формат номера.\n"
#             "Введите номер в формате: +996XXXXXXXXX"
#         )
#         return
#
#     # Создаем запрос на регистрацию
#     request_id = await db.create_registration_request(
#         telegram_id=message.from_user.id,
#         full_name=message.from_user.full_name,
#         phone=phone
#     )
#
#     if request_id == 0:
#         await message.answer(
#             "⏳ У вас уже есть активный запрос на регистрацию.\n"
#             "Пожалуйста, дождитесь ответа от администратора."
#         )
#         await state.clear()
#         return
#
#     await message.answer(
#         f"✅ Запрос на регистрацию отправлен!\n\n"
#         f"📱 Телефон: {phone}\n"
#         f"👤 Имя: {message.from_user.full_name}\n\n"
#         f"Администратор салона рассмотрит ваш запрос в ближайшее время.\n"
#         f"Вы получите уведомление о результате."
#     )
#
#     # Уведомляем всех владельцев салонов
#     import aiosqlite
#     async with aiosqlite.connect(db.db_path) as conn:
#         conn.row_factory = aiosqlite.Row
#         async with conn.execute("SELECT telegram_id, name FROM salon_owners WHERE is_active = 1") as cursor:
#             owners = await cursor.fetchall()
#
#     for owner in owners:
#         try:
#             await message.bot.send_message(
#                 owner['telegram_id'],
#                 f"🔔 *Новый запрос на регистрацию мастера!*\n\n"
#                 f"👤 Имя: {message.from_user.full_name}\n"
#                 f"📱 Телефон: {phone}\n"
#                 f"🆔 Telegram ID: {message.from_user.id}\n\n"
#                 f"Используйте /admin для просмотра запросов",
#                 parse_mode="Markdown"
#             )
#         except Exception as e:
#             print(f"Failed to notify owner: {e}")
#
#     await state.clear()