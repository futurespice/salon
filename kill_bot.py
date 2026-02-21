#!/usr/bin/env python3
"""
Скрипт для поиска и завершения запущенных процессов бота
"""
import subprocess
import sys


def find_bot_processes():
    """Найти все процессы, связанные с ботом"""
    print("\n" + "=" * 60)
    print("🔍 Поиск запущенных процессов бота...")
    print("=" * 60 + "\n")
    
    try:
        # Ищем процессы Python с bot.main или bot/main.py
        result = subprocess.run(
            ['ps', 'aux'], 
            capture_output=True, 
            text=True
        )
        
        lines = result.stdout.split('\n')
        bot_processes = []
        
        for line in lines:
            if 'python' in line.lower() and ('bot.main' in line or 'bot/main' in line):
                # Пропускаем текущий процесс
                if 'kill_bot.py' in line or 'ps aux' in line:
                    continue
                bot_processes.append(line)
        
        if not bot_processes:
            print("✅ Активных процессов бота не найдено")
            print("\n💡 Возможные причины ошибки:")
            print("   1. Бот запущен на другом компьютере/сервере")
            print("   2. Бот запущен в другом терминале")
            print("   3. Webhook настроен вместо polling")
            print("\n📝 Проверьте:")
            print("   • Закройте все терминалы и попробуйте снова")
            print("   • Проверьте, не запущен ли бот на сервере (Google Cloud, VPS)")
            return []
        
        print(f"⚠️  Найдено процессов: {len(bot_processes)}\n")
        
        for i, proc in enumerate(bot_processes, 1):
            parts = proc.split()
            if len(parts) >= 2:
                pid = parts[1]
                print(f"{i}. PID: {pid}")
                print(f"   {' '.join(parts[10:])}\n")
        
        return bot_processes
    
    except Exception as e:
        print(f"❌ Ошибка при поиске процессов: {e}")
        return []


def kill_processes(processes):
    """Завершить процессы"""
    if not processes:
        return
    
    print("=" * 60)
    choice = input("❓ Завершить все найденные процессы? (да/нет): ").strip().lower()
    
    if choice in ['да', 'yes', 'y', 'д']:
        for proc in processes:
            parts = proc.split()
            if len(parts) >= 2:
                pid = parts[1]
                try:
                    subprocess.run(['kill', '-9', pid], check=True)
                    print(f"✅ Процесс {pid} завершен")
                except Exception as e:
                    print(f"❌ Не удалось завершить процесс {pid}: {e}")
        
        print("\n" + "=" * 60)
        print("✅ Завершение процессов выполнено!")
        print("=" * 60)
        print("\n📝 Теперь можно запустить бота:")
        print("   python -m bot.main")
        print("\n")
    else:
        print("\n❌ Отменено")


if __name__ == '__main__':
    try:
        processes = find_bot_processes()
        if processes:
            kill_processes(processes)
    except KeyboardInterrupt:
        print("\n\n❌ Прервано пользователем")
        sys.exit(1)
