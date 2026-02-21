# 🔧 Исправление проблемы дублирования БД

## ❌ Проблема
Создавались две базы данных:
1. `/Users/azatmurzaev/Desktop/salon/beauty_bot.db` (из seed_data.py)
2. `/Users/azatmurzaev/Desktop/salon/bot/beauty_bot.db` (из bot/main.py)

## ✅ Решение


### Изменено 3 файла:

#### 1. `bot/config.py`
```python
# БЫЛО:
database_path: str = "../beauty_bot.db"

# СТАЛО:
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "beauty_bot.db"
database_path: str = str(DB_PATH)
```

#### 2. `seed_data.py`
```python
# БЫЛО:
db_path = "beauty_bot.db"

# СТАЛО:
BASE_DIR = Path(__file__).parent
db_path = str(BASE_DIR / "beauty_bot.db")
```

#### 3. `update_owner_id.py`
```python
# БЫЛО:
db_path = "beauty_bot.db"

# СТАЛО:
BASE_DIR = Path(__file__).parent
db_path = str(BASE_DIR / "beauty_bot.db")
```

### Добавлено 3 файла:

1. **`.gitignore`** - Исключает БД из git
2. **`cleanup_db.py`** - Скрипт для очистки старых БД
3. **`README.md`** - Полная документация

## 🚀 Что делать дальше?

### Вариант 1: Быстрый старт (если нет важных данных)
```bash
# Удалить старые БД
python cleanup_db.py

# Создать новую БД с тестовыми данными
python seed_data.py

# Настроить владельцев
python update_owner_id.py

# Запустить бота
python -m bot.main
```

### Вариант 2: Сохранить данные из существующей БД
```bash
# Если в /Users/azatmurzaev/Desktop/salon/beauty_bot.db есть важные данные
# просто удалите bot/beauty_bot.db:
rm bot/beauty_bot.db

# И запускайте бота:
python -m bot.main
```

## 📊 Проверка

После исправления должна быть только ОДНА БД:
```
/Users/azatmurzaev/Desktop/salon/beauty_bot.db ✅
```

## 🎯 Результат

Теперь все скрипты используют единую БД независимо от того, откуда запускаются:
- ✅ `python seed_data.py` → `/salon/beauty_bot.db`
- ✅ `python update_owner_id.py` → `/salon/beauty_bot.db`
- ✅ `python -m bot.main` → `/salon/beauty_bot.db`

---
**Дата исправления:** $(date +%Y-%m-%d)
**Статус:** ✅ Готово к использованию
