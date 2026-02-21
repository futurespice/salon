from aiogram.fsm.state import State, StatesGroup

class BookingStates(StatesGroup):
    """Состояния для записи клиента"""
    choosing_salon = State()
    choosing_service = State()
    choosing_master = State()
    choosing_date = State()
    choosing_time = State()
    entering_name = State()
    entering_phone = State()
    confirming = State()

class MasterStates(StatesGroup):
    """Состояния для мастера"""
    viewing_calendar = State()

class AddMasterStates(StatesGroup):
    """Состояния для добавления нового мастера"""
    entering_name = State()
    entering_specialization = State()
    entering_work_hours = State()

class RegistrationStates(StatesGroup):
    """Состояния для регистрации мастера"""
    entering_code = State()
    selecting_master = State()
    confirming = State()