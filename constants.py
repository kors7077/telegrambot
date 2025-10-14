from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# Текстовые константы
WELCOME_TEXT = """
🤖 Добро пожаловать в бот-напоминаний!

Основные команды:
/add - Добавить новое напоминание
/bot - Быстрое напоминание (через 10 мин)
/my_reminders - Мои напоминания
/delete_reminder - Удалить напоминание
/help - Полная справка

Бот обрабатывает только команды начинающиеся с "/"
"""

HELP_TEXT = """
📋 Правила использования бота:

Основные команды:
/start - Начать работу с ботом
/add - Добавить напоминание с выбором времени
/bot - Быстрое напоминание через 10 минут
/my_reminders - Список моих напоминаний
/delete_reminder - Удалить напоминание
/help - Эта справка

Формат команд:
- Все команды начинаются с символа "/"
- После /bot укажите вашу задачу
- Пример: `/bot позвонить маме`

Функции напоминаний:
⏰ - Отложить напоминание на 10 минут
✅ - Отметить как выполненное
🗑️ - Удалить напоминание
"""

# Клавиатуры
def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="/add"), KeyboardButton(text="/my_reminders")],
            [KeyboardButton(text="/help"), KeyboardButton(text="/delete_reminder")]
        ],
        resize_keyboard=True
    )

def get_reminder_keyboard(reminder_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⏰ Отложить на 10 мин", callback_data=f"postpone_{reminder_id}"),
            InlineKeyboardButton(text="✅ Выполнено", callback_data=f"done_{reminder_id}")
        ],
        [
            InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"delete_{reminder_id}")
        ]
    ])

def get_time_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="10 секунд", callback_data="time_10s"),
            InlineKeyboardButton(text="1 минута", callback_data="time_1"),
            InlineKeyboardButton(text="5 минут", callback_data="time_5")
        ],
        [
            InlineKeyboardButton(text="10 минут", callback_data="time_10"),
            InlineKeyboardButton(text="30 минут", callback_data="time_30")
        ],
        [
            InlineKeyboardButton(text="1 час", callback_data="time_60"),
            InlineKeyboardButton(text="3 часа", callback_data="time_180")
        ],
        [
            InlineKeyboardButton(text="Завтра", callback_data="time_tomorrow"),
            InlineKeyboardButton(text="Через неделю", callback_data="time_week")
        ]
    ])

# Сообщения
TASK_PROMPT = "📝 Введите вашу задачу для напоминания:\nПример: 'Позвонить маме'"
NO_ACTIVE_REMINDERS = "📝 У вас нет активных напоминаний"
NO_ACTIVE_REMINDERS_DELETE = "📝 У вас нет активных напоминаний для удаления"
REMINDER_SET = "✅ Напоминание установлено!\n📝 Задача: {task}\n⏰ Напомню: {time}"
INVALID_COMMAND = "❌ Команда не распознана. Используйте /help для просмотра доступных команд"
BOT_COMMAND_ERROR = "❌ Пожалуйста, укажите задачу после команды /bot\nПример: `/bot позвонить маме`"
DELETE_PROMPT = "🗑️ **Выберите номера напоминаний для удаления:**\n\n{reminders_list}\n\n📝 **Введите номера через пробел:**\nПример: `1 3 5` или `2`"