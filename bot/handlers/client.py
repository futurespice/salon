from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from datetime import datetime

from bot.states import BookingStates
from bot.keyboards.client import (
    main_menu_kb, salons_kb, services_kb,
    masters_kb, dates_kb, time_slots_kb, my_bookings_kb, booking_detail_kb
)
from bot.database import Database
from bot.utils.phone import format_phone, normalize_phone

router = Router()


@router.message(F.text == "📅 Записаться")
async def start_booking(message: Message, state: FSMContext, db: Database):
    """Начало процесса записи"""
    salons = await db.get_active_salons()

    if not salons:
        await message.answer("😔 К сожалению, сейчас нет доступных салонов.")
        return

    await message.answer(
        "Выберите салон:",
        reply_markup=salons_kb(salons)
    )
    await state.set_state(BookingStates.choosing_salon)


@router.callback_query(F.data.startswith("salon_"))
async def choose_salon(callback: CallbackQuery, state: FSMContext, db: Database):
    """Выбор салона"""
    salon_id = int(callback.data.split("_")[1])
    await state.update_data(salon_id=salon_id)

    services = await db.get_services_by_salon(salon_id)

    if not services:
        await callback.message.edit_text("😔 В этом салоне пока нет доступных услуг.")
        await callback.answer()
        return

    await callback.message.edit_text(
        "Выберите услугу:",
        reply_markup=services_kb(services)
    )
    await state.set_state(BookingStates.choosing_service)
    await callback.answer()


@router.callback_query(F.data.startswith("service_"))
async def choose_service(callback: CallbackQuery, state: FSMContext, db: Database):
    """Выбор услуги"""
    service_id = int(callback.data.split("_")[1])
    await state.update_data(service_id=service_id)

    data = await state.get_data()

    # Получаем ВСЕХ активных мастеров салона
    all_masters = await db.get_masters_by_salon(data['salon_id'])

    if not all_masters:
        await callback.message.edit_text(
            "😔 В этом салоне пока нет мастеров.\n"
            "Попробуйте выбрать другой салон."
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        "Выберите мастера:",
        reply_markup=masters_kb(all_masters)
    )
    await state.set_state(BookingStates.choosing_master)
    await callback.answer()


@router.callback_query(F.data.startswith("pick_master_"))
async def choose_master(callback: CallbackQuery, state: FSMContext):
    """Выбор мастера"""
    master_id = int(callback.data.split("_")[2])
    await state.update_data(master_id=master_id)

    await callback.message.edit_text(
        "Выберите дату:",
        reply_markup=dates_kb()
    )
    await state.set_state(BookingStates.choosing_date)
    await callback.answer()


@router.callback_query(F.data.startswith("date_"))
async def choose_date(callback: CallbackQuery, state: FSMContext, db: Database):
    """Выбор даты"""
    date = callback.data.split("_", 1)[1]
    await state.update_data(date=date)

    data = await state.get_data()

    # Получаем длительность услуги
    service = await db.get_service(data['service_id'])

    # Получаем свободные слоты
    available_slots = await db.get_available_time_slots(
        data['master_id'],
        date,
        service['duration']
    )

    if not available_slots:
        await callback.message.edit_text(
            f"😔 На {date} нет свободных слотов.\nВыберите другую дату:",
            reply_markup=dates_kb()
        )
        await callback.answer("Нет свободных слотов на эту дату", show_alert=True)
        return

    await callback.message.edit_text(
        f"Выберите время на {date}:\n(Свободных слотов: {len(available_slots)})",
        reply_markup=time_slots_kb(available_slots, date)
    )
    await state.set_state(BookingStates.choosing_time)
    await callback.answer()


@router.callback_query(F.data.startswith("time_"))
async def choose_time(callback: CallbackQuery, state: FSMContext, db: Database):
    """Выбор времени — переходим к вводу имени"""
    parts = callback.data.split("_")
    date = parts[1]
    time = parts[2]

    await state.update_data(time=time)

    # Проверяем, есть ли сохранённые данные клиента
    saved = await db.get_client_saved_data(callback.from_user.id)

    if saved:
        await callback.message.edit_text(
            f"Ваши данные с прошлой записи:\n"
            f"👤 {saved['name']}\n"
            f"📱 {format_phone(saved['phone'])}\n\n"
            f"Использовать эти данные?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Да, записаться", callback_data="use_saved_data")],
                [InlineKeyboardButton(text="✏️ Ввести заново", callback_data="enter_new_data")]
            ])
        )
        await state.update_data(saved_name=saved['name'], saved_phone=saved['phone'])
    else:
        await callback.message.edit_text("👤 Введите ваше имя:")
        await state.set_state(BookingStates.entering_name)
    await callback.answer()


@router.callback_query(F.data == "use_saved_data")
async def use_saved_data(callback: CallbackQuery, state: FSMContext, db: Database):
    """Использовать сохранённые данные"""
    data = await state.get_data()
    name = data.get('saved_name')
    phone = data.get('saved_phone')

    if not name or not phone:
        await callback.answer("Ошибка, введите данные заново", show_alert=True)
        await callback.message.edit_text("👤 Введите ваше имя:")
        await state.set_state(BookingStates.entering_name)
        return

    await _create_booking(callback.message, callback.from_user.id, name, phone, state, db)
    await callback.answer()


@router.callback_query(F.data == "enter_new_data")
async def enter_new_data(callback: CallbackQuery, state: FSMContext):
    """Ввести данные заново"""
    await callback.message.edit_text("👤 Введите ваше имя:")
    await state.set_state(BookingStates.entering_name)
    await callback.answer()


@router.message(BookingStates.entering_name)
async def enter_name(message: Message, state: FSMContext):
    """Ввод имени клиента"""
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("❌ Имя слишком короткое. Введите ваше имя:")
        return

    await state.update_data(client_name=name)
    await message.answer(
        f"👤 {name}\n\n"
        f"📱 Введите номер телефона:\n"
        f"Например: 0555 123 456"
    )
    await state.set_state(BookingStates.entering_phone)


@router.message(BookingStates.entering_phone)
async def enter_phone(message: Message, state: FSMContext, db: Database):
    """Ввод телефона и создание записи"""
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
    client_name = data.get('client_name', message.from_user.full_name)

    await _create_booking(message, message.from_user.id, client_name, phone, state, db)


async def _create_booking(message: Message, user_id: int, client_name: str, phone: str, state: FSMContext, db: Database):
    """Общая функция создания записи"""
    data = await state.get_data()

    booking_datetime = f"{data['date']} {data['time']}:00"

    service = await db.get_service(data['service_id'])
    master = await db.get_master(data['master_id'])

    is_available = await db.is_slot_available(
        data['master_id'],
        booking_datetime,
        service['duration']
    )

    if not is_available:
        await message.answer(
            "😔 К сожалению, это время уже занято.\n"
            "Пожалуйста, начните запись заново: /start",
            reply_markup=main_menu_kb()
        )
        await state.clear()
        return

    booking_id = await db.create_booking({
        'client_telegram_id': user_id,
        'client_name': client_name,
        'client_phone': phone,
        'master_id': data['master_id'],
        'service_id': data['service_id'],
        'booking_datetime': booking_datetime
    })

    if not booking_id:
        await message.answer(
            "😔 К сожалению, кто-то успел занять это время раньше вас.\n"
            "Пожалуйста, выберите другое время.",
            reply_markup=main_menu_kb()
        )
        await state.clear()
        return

    await message.answer(
        f"✅ *Запись создана!*\n\n"
        f"📅 {data['date']} в {data['time']}\n"
        f"💇 {service['name']} ({service['duration']} мин)\n"
        f"💰 {int(service['price'])} сом\n"
        f"👤 {client_name}\n"
        f"📱 {format_phone(phone)}\n\n"
        f"*Ваш мастер: {master['name']}*\n"
        f"💼 {master['specialization']}\n"
        f"🕐 График: {master['work_start']} - {master['work_end']}\n\n"
        f"_Запись #{booking_id} — ожидайте подтверждения_",
        parse_mode="Markdown",
        reply_markup=main_menu_kb()
    )

    if master['telegram_id']:
        try:
            await message.bot.send_message(
                master['telegram_id'],
                f"🔔 *Новая запись!*\n\n"
                f"👤 {client_name}\n"
                f"📱 {format_phone(phone)}\n"
                f"💇 {service['name']}\n"
                f"🕐 {data['date']} {data['time']}\n"
                f"⏱ {service['duration']} мин",
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"Failed to notify master: {e}")

    await state.clear()


@router.message(F.text == "📋 Мои записи")
async def my_bookings(message: Message, db: Database):
    """Просмотр записей клиента"""
    bookings = await db.get_client_bookings(message.from_user.id)

    if not bookings:
        await message.answer(
            "У вас пока нет активных записей.\n\n"
            "Нажмите 📅 Записаться, чтобы создать новую запись.",
            reply_markup=main_menu_kb()
        )
        return

    text = "📋 *Ваши записи:*\n\n"
    for i, booking in enumerate(bookings, 1):
        text += f"{i}. 🕐 {booking['booking_datetime'][:16]}\n"
        text += f"   💇 {booking['service_name']}\n"
        text += f"   👤 {booking['master_name']}\n"
        text += f"   🏢 {booking['salon_name']}\n"
        text += f"   📊 Статус: {booking['status']}\n\n"

    text += "_Нажмите на запись для подробностей_"

    await message.answer(text, parse_mode="Markdown", reply_markup=my_bookings_kb(bookings))


@router.callback_query(F.data.startswith("view_booking_"))
async def view_booking_detail(callback: CallbackQuery, db: Database):
    """Детали записи"""
    booking_id = int(callback.data.split("_")[2])
    booking = await db.get_booking(booking_id)

    if not booking:
        await callback.answer("Запись не найдена", show_alert=True)
        return

    text = f"📋 *Запись #{booking['id']}*\n\n"
    text += f"🕐 Время: {booking['booking_datetime']}\n"
    text += f"💇 Услуга: {booking['service_name']}\n"
    text += f"👤 Мастер: {booking['master_name']}\n"
    text += f"📱 Телефон: {format_phone(booking['client_phone'])}\n"
    text += f"📊 Статус: {booking['status']}\n"

    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=booking_detail_kb(booking_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cancel_booking_"))
async def cancel_booking(callback: CallbackQuery, db: Database):
    """Отмена записи клиентом"""
    booking_id = int(callback.data.split("_")[2])

    # Проверяем возможность отмены
    can_cancel, message_text = await db.can_cancel_booking(booking_id)

    if not can_cancel:
        await callback.answer(message_text, show_alert=True)
        return

    # Получаем данные мастера для уведомления
    booking = await db.get_booking(booking_id)
    master = await db.get_master(booking['master_id'])

    # Отменяем запись
    await db.cancel_booking(booking_id)

    await callback.message.edit_text(
        f"✅ Запись #{booking_id} отменена."
    )

    # Уведомляем мастера
    try:
        await callback.bot.send_message(
            master['telegram_id'],
            f"❌ Клиент отменил запись:\n\n"
            f"👤 {booking['client_name']}\n"
            f"🕐 {booking['booking_datetime']}\n"
            f"💇 {booking['service_name']}"
        )
    except:
        pass

    await callback.answer("Запись отменена")


@router.callback_query(F.data == "back_to_my_bookings")
async def back_to_bookings(callback: CallbackQuery, db: Database):
    """Возврат к списку записей"""
    bookings = await db.get_client_bookings(callback.from_user.id)

    text = "📋 *Ваши записи:*\n\n"
    for i, booking in enumerate(bookings, 1):
        text += f"{i}. 🕐 {booking['booking_datetime'][:16]}\n"
        text += f"   💇 {booking['service_name']}\n"
        text += f"   👤 {booking['master_name']}\n\n"

    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=my_bookings_kb(bookings)
    )
    await callback.answer()


# Навигация назад
@router.callback_query(F.data == "back_to_salons")
async def back_to_salons(callback: CallbackQuery, state: FSMContext, db: Database):
    salons = await db.get_active_salons()
    await callback.message.edit_text("Выберите салон:", reply_markup=salons_kb(salons))
    await state.set_state(BookingStates.choosing_salon)
    await callback.answer()


@router.callback_query(F.data == "back_to_services")
async def back_to_services(callback: CallbackQuery, state: FSMContext, db: Database):
    data = await state.get_data()
    services = await db.get_services_by_salon(data['salon_id'])
    await callback.message.edit_text("Выберите услугу:", reply_markup=services_kb(services))
    await state.set_state(BookingStates.choosing_service)
    await callback.answer()


@router.callback_query(F.data == "back_to_masters")
async def back_to_masters(callback: CallbackQuery, state: FSMContext, db: Database):
    data = await state.get_data()
    all_masters = await db.get_masters_by_salon(data['salon_id'])
    await callback.message.edit_text("Выберите мастера:", reply_markup=masters_kb(all_masters))
    await state.set_state(BookingStates.choosing_master)
    await callback.answer()


@router.callback_query(F.data == "back_to_dates")
async def back_to_dates(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Выберите дату:", reply_markup=dates_kb())
    await state.set_state(BookingStates.choosing_date)
    await callback.answer()