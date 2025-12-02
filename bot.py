import asyncio
import logging
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup  
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv

from database import db
from service import ReminderService
from constants import *

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Токен бота - ПРЯМО В КОДЕ
BOT_TOKEN = "8317850668:AAFOmjj-vTMbTZlUKaAFrEcfgw22G4dUrQg"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler()

# Инициализация сервиса
service = ReminderService()

class ReminderStates(StatesGroup):
    waiting_for_task = State()
    waiting_for_time = State()
    waiting_for_delete_numbers = State()

async def startup():
    """Запуск приложения"""
    try:
        await db.connect()
        logger.info("✅ База данных подключена (SQLite)")
    except Exception as e:
        logger.error(f"❌ Ошибка подключения к БД: {e}")
        # Создаем простую базу данных в памяти, если файловая не работает
        db.db_path = ":memory:"
        await db.connect()
        logger.info("✅ Используем временную базу в памяти")
    
    # Запускаем периодическую проверку напоминаний
    scheduler.add_job(
        check_due_reminders,
        'interval',
        seconds=30
    )
    
    scheduler.start()

async def shutdown():
    """Завершение работы приложения"""
    await db.close()
    logger.info("База данных отключена")

async def check_due_reminders():
    """Проверка напоминаний, которые пора отправить"""
    try:
        reminders = await db.get_due_reminders()
        
        for reminder in reminders:
            await send_reminder(
                reminder['user_id'],
                reminder['task'],
                reminder['id'],
                reminder.get('chat_id'),
                reminder.get('message_id')
            )
            await db.update_reminder_status(reminder['id'], 'sent')
            
    except Exception as e:
        logger.error(f"Ошибка при проверке напоминаний: {e}")

async def send_reminder(user_id: int, task: str, reminder_id: int, 
                       chat_id: int = None, message_id: int = None):
    """Отправка напоминания"""
    try:
        message = await bot.send_message(
            user_id,
            f"🔔 **Напоминание!**\n📝 {task}",
            reply_markup=get_reminder_keyboard(reminder_id)
        )
        
        # Сохраняем ID сообщения
        await db.update_message_ids(reminder_id, message.chat.id, message.message_id)
        
        logger.info(f"Напоминание отправлено пользователю {user_id}: {task}")
        
    except Exception as e:
        logger.error(f"Ошибка при отправке напоминания: {e}")

# Основные обработчики команд
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("🤖 Бот запущен! Используйте /help для списка команд")

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    await message.answer(HELP_TEXT)

@dp.message(Command("add"))
async def cmd_add(message: types.Message, state: FSMContext):
    await message.answer("📝 Введите вашу напоминание:")
    await state.set_state(ReminderStates.waiting_for_task)

@dp.message(ReminderStates.waiting_for_task)
async def process_task(message: types.Message, state: FSMContext):
    task = message.text
    await state.update_data(task=task)
    await message.answer(f"📝 Задача: {task}\n⏰ Выберите время:", reply_markup=get_time_keyboard())
    await state.set_state(ReminderStates.waiting_for_time)

@dp.callback_query(ReminderStates.waiting_for_time, F.data.startswith("time_"))
async def process_time(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    task = data['task']
    
    # Простое время - через 10 минут
    from datetime import datetime, timedelta
    remind_time = datetime.now() + timedelta(minutes=10)
    
    reminder_id = await db.add_reminder(callback.from_user.id, task, remind_time)
    
    await callback.message.answer(f"✅ Напоминание установлено!\n📝 {task}\n⏰ Через 10 минут")
    await state.clear()

async def main():
    await startup()
    
    try:
        logger.info("🤖 Бот запущен!")
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Ошибка: {e}")
    finally:
        await shutdown()

if __name__ == "__main__":
    asyncio.run(main())