3import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from repository import ReminderRepository
from service import ReminderService
from constants import *

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Токен
BOT_TOKEN = "8317850668:AAFOmjj-vTMbTZlUKaAFrEcfgw22G4dUrQg"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler()

# Инициализация репозитория и сервиса
repository = ReminderRepository()
service = ReminderService(repository)

class ReminderStates(StatesGroup):
    waiting_for_task = State()
    waiting_for_time = State()
    waiting_for_delete_numbers = State()

# Функция отправки напоминания
async def send_reminder(user_id: int, task: str, reminder_id: int):
    try:
        await bot.send_message(
            user_id,
            f"🔔 **Напоминание!**\n📝 {task}",
            reply_markup=get_reminder_keyboard(reminder_id)
        )
        logger.info(f"Reminder sent to user {user_id}: {task}")
    except Exception as e:
        logger.error(f"Error sending reminder: {e}")

# Обработчики команд
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    logger.info(f"User {message.from_user.id} started bot")
    try:
        text, keyboard = service.handle_start(message.from_user.id)
        await message.answer(text, reply_markup=keyboard)
        logger.info(f"Start command processed for user {message.from_user.id}")
    except Exception as e:
        logger.error(f"Error in start command: {e}")
        await message.answer("❌ Произошла ошибка")

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    logger.info(f"User {message.from_user.id} requested help")
    try:
        text, _ = service.handle_help(message.from_user.id)
        await message.answer(text)
        logger.info(f"Help command processed for user {message.from_user.id}")
    except Exception as e:
        logger.error(f"Error in help command: {e}")
        await message.answer("❌ Произошла ошибка")

@dp.message(Command("bot"))
async def cmd_bot(message: types.Message):
    user_id = message.from_user.id
    logger.info(f"User {user_id} used bot command: {message.text}")
    try:
        task, time_text, remind_time = service.handle_bot_command(user_id, message.text)
        reminder_id = repository.add_reminder(user_id, task, remind_time)
        
        scheduler.add_job(
            send_reminder,
            'date',
            run_date=remind_time,
            args=[user_id, task, reminder_id]
        )
        
        await message.answer(REMINDER_SET.format(task=task, time=time_text))
        logger.info(f"Bot command processed for user {user_id}")
    except ValueError as e:
        if str(e) == "empty_task":
            await message.answer(BOT_COMMAND_ERROR)
        else:
            await message.answer("❌ Произошла ошибка")
            logger.error(f"Error in bot command: {e}")
    except Exception as e:
        logger.error(f"Error in bot command: {e}")
        await message.answer("❌ Произошла ошибка")

@dp.message(Command("add"))
async def cmd_add(message: types.Message, state: FSMContext):
    logger.info(f"User {message.from_user.id} started add reminder")
    try:
        prompt = service.handle_add_command(message.from_user.id)
        await message.answer(prompt)
        await state.set_state(ReminderStates.waiting_for_task)
        logger.info(f"Add command processed for user {message.from_user.id}")
    except Exception as e:
        logger.error(f"Error in add command: {e}")
        await message.answer("❌ Произошла ошибка")

@dp.message(ReminderStates.waiting_for_task)
async def process_task(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    logger.info(f"User {user_id} entered task: {message.text}")
    try:
        task = message.text
        await state.update_data(task=task)
        text, keyboard = service.process_task_input(user_id, task)
        await message.answer(text, reply_markup=keyboard)
        await state.set_state(ReminderStates.waiting_for_time)
        logger.info(f"Task processed for user {user_id}")
    except Exception as e:
        logger.error(f"Error processing task: {e}")
        await message.answer("❌ Произошла ошибка")

@dp.callback_query(ReminderStates.waiting_for_time, F.data.startswith("time_"))
async def process_time(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    logger.info(f"User {user_id} selected time: {callback.data}")
    try:
        user_data = await state.get_data()
        task = user_data['task']
        
        task_text, time_text, remind_time = service.process_time_selection(user_id, task, callback.data)
        reminder_id = repository.add_reminder(user_id, task, remind_time)
        
        scheduler.add_job(
            send_reminder,
            'date',
            run_date=remind_time,
            args=[user_id, task, reminder_id]
        )
        
        await callback.message.edit_text(REMINDER_SET.format(task=task_text, time=time_text))
        await state.clear()
        logger.info(f"Time selection processed for user {user_id}")
    except Exception as e:
        logger.error(f"Error processing time: {e}")
        await callback.message.answer("❌ Произошла ошибка")

@dp.message(Command("my_reminders"))
async def cmd_my_reminders(message: types.Message):
    user_id = message.from_user.id
    logger.info(f"User {user_id} requested reminders list")
    try:
        reminders = service.get_user_reminders(user_id)
        text = service.format_reminders_list(reminders)
        await message.answer(text)
        logger.info(f"Reminders list sent to user {user_id}")
    except Exception as e:
        logger.error(f"Error getting reminders: {e}")
        await message.answer("❌ Произошла ошибка")

@dp.message(Command("delete_reminder"))
async def cmd_delete_reminder(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    logger.info(f"User {user_id} started delete process")
    try:
        text, reminders = service.handle_delete_command(user_id)
        await state.update_data(reminders_list=reminders)
        await message.answer(text)
        await state.set_state(ReminderStates.waiting_for_delete_numbers)
        logger.info(f"Delete command processed for user {user_id}")
    except Exception as e:
        logger.error(f"Error in delete command: {e}")
        await message.answer("❌ Произошла ошибка")

@dp.message(ReminderStates.waiting_for_delete_numbers)
async def process_delete_numbers(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    logger.info(f"User {user_id} entered numbers for deletion: {message.text}")
    try:
        state_data = await state.get_data()
        reminders = state_data.get('reminders_list', [])
        
        result = service.process_delete_numbers(user_id, message.text, reminders)
        await message.answer(result)
        await state.clear()
        logger.info(f"Deletion processed for user {user_id}")
    except ValueError as e:
        error_msg = str(e)
        if error_msg == "invalid_numbers":
            await message.answer("❌ Ошибка: введите только числа через пробел\nПример: `1 3 5`")
        elif error_msg.startswith("number_out_of_range"):
            max_num = error_msg.split(":")[1]
            await message.answer(f"❌ Ошибка: введите числа от 1 до {max_num}")
        elif error_msg == "no_valid_numbers":
            await message.answer("❌ Не выбрано ни одного корректного номера")
        else:
            await message.answer("❌ Произошла ошибка")
        logger.warning(f"Validation error in deletion: {e}")
    except Exception as e:
        logger.error(f"Error processing deletion: {e}")
        await message.answer("❌ Произошла ошибка")

@dp.callback_query(F.data.startswith("postpone_") | F.data.startswith("done_") | F.data.startswith("delete_"))
async def handle_reminder_actions(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    action, reminder_id = callback.data.split('_')
    reminder_id = int(reminder_id)
    
    logger.info(f"User {user_id} performed action {action} on reminder {reminder_id}")
    try:
        result_action, task, new_time = service.handle_reminder_action(user_id, action, reminder_id)
        
        if result_action == "postpone":
            scheduler.add_job(
                send_reminder,
                'date',
                run_date=new_time,
                args=[user_id, task, reminder_id]
            )
            await callback.message.edit_text(
                f"⏰ Напоминание отложено на 10 минут!\n"
                f"📝 Задача: {task}\n"
                f"🕐 Новое время: {new_time.strftime('%H:%M')}"
            )
        elif result_action == "done":
            await callback.message.edit_text(f"✅ Задача выполнена: {task}")
        elif result_action == "delete":
            await callback.message.edit_text(f"🗑️ Напоминание удалено: {task}")
        
        logger.info(f"Reminder action {action} processed for user {user_id}")
    except ValueError as e:
        if str(e) == "reminder_not_found":
            await callback.answer("❌ Напоминание не найдено")
        else:
            await callback.answer("❌ Произошла ошибка")
        logger.warning(f"Error in reminder action: {e}")
    except Exception as e:
        logger.error(f"Error in reminder action: {e}")
        await callback.answer("❌ Произошла ошибка")

@dp.message()
async def handle_other_messages(message: types.Message):
    if not message.text.startswith('/'):
        return
    
    logger.warning(f"User {message.from_user.id} sent unknown command: {message.text}")
    await message.answer(INVALID_COMMAND)

# Запуск бота
async def main():
    # Запуск планировщика
    scheduler.start()
    
    logger.info("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())