from datetime import datetime, timedelta
from typing import List, Tuple
from repository import ReminderRepository
from constants import *

class ReminderService:
    def __init__(self, repository: ReminderRepository):
        self.repository = repository
    
    def handle_start(self, user_id: int):
        self.repository.add_history(user_id, "start")
        return WELCOME_TEXT, get_main_keyboard()
    
    def handle_help(self, user_id: int):
        self.repository.add_history(user_id, "help")
        return HELP_TEXT, None
    
    def handle_bot_command(self, user_id: int, command_text: str) -> Tuple[str, str, datetime]:
        task = command_text.replace('/bot', '').strip()
        if not task:
            raise ValueError("empty_task")
        
        self.repository.add_history(user_id, "bot", task)
        remind_time = datetime.now() + timedelta(minutes=10)
        reminder_id = self.repository.add_reminder(user_id, task, remind_time)
        
        return task, remind_time.strftime('%H:%M'), remind_time
    
    def handle_add_command(self, user_id: int):
        self.repository.add_history(user_id, "add")
        return TASK_PROMPT
    
    def process_task_input(self, user_id: int, task: str):
        return f"📝 Задача: {task}\n⏰ Выберите время напоминания:", get_time_keyboard()
    
    def process_time_selection(self, user_id: int, task: str, time_option: str) -> Tuple[str, str, datetime]:
        now = datetime.now()
        time_mapping = {
            "time_10s": (timedelta(seconds=10), "через 10 секунд"),
            "time_1": (timedelta(minutes=1), "через 1 минуту"),
            "time_5": (timedelta(minutes=5), "через 5 минут"),
            "time_10": (timedelta(minutes=10), "через 10 минут"),
            "time_30": (timedelta(minutes=30), "через 30 минут"),
            "time_60": (timedelta(hours=1), "через 1 час"),
            "time_180": (timedelta(hours=3), "через 3 часа"),
            "time_tomorrow": (timedelta(days=1), "завтра"),
            "time_week": (timedelta(weeks=1), "через неделю")
        }
        
        delta, time_text = time_mapping.get(time_option, (timedelta(minutes=10), "через 10 минут"))
        remind_time = now + delta
        
        self.repository.add_history(user_id, "add_task", f"{task} - {time_text}")
        self.repository.add_reminder(user_id, task, remind_time)
        
        full_time_text = f"{time_text} ({remind_time.strftime('%d.%m.%Y %H:%M:%S')})"
        return task, full_time_text, remind_time
    
    def get_user_reminders(self, user_id: int) -> List[Tuple]:
        return self.repository.get_active_reminders(user_id)
    
    def format_reminders_list(self, reminders: List[Tuple]) -> str:
        if not reminders:
            return NO_ACTIVE_REMINDERS
        
        text = "⏰ **Ваши напоминания:**\n\n"
        for i, reminder in enumerate(reminders, 1):
            reminder_id, task, remind_at = reminder
            text += f"{i}. 📝 {task}\n"
            text += f"   🕐 {remind_at.strftime('%d.%m.%Y %H:%M:%S')}\n"
            text += f"   🆔 ID: {reminder_id}\n\n"
        
        text += "💡 Для удаления используйте /delete_reminder"
        return text
    
    def handle_delete_command(self, user_id: int) -> Tuple[str, List[Tuple]]:
        self.repository.add_history(user_id, "delete_reminder")
        reminders = self.get_user_reminders(user_id)
        
        if not reminders:
            return NO_ACTIVE_REMINDERS_DELETE, []
        
        reminders_text = ""
        for i, reminder in enumerate(reminders, 1):
            reminder_id, task, remind_at = reminder
            time_str = remind_at.strftime('%H:%M:%S')
            reminders_text += f"{i}. {task} ({time_str})\n"
        
        return DELETE_PROMPT.format(reminders_list=reminders_text), reminders
    
    def process_delete_numbers(self, user_id: int, numbers_text: str, reminders: List[Tuple]) -> str:
        try:
            numbers = [int(num) for num in numbers_text.split()]
        except ValueError:
            raise ValueError("invalid_numbers")
        
        valid_numbers = []
        for num in numbers:
            if 1 <= num <= len(reminders):
                valid_numbers.append(num)
            else:
                raise ValueError(f"number_out_of_range:{len(reminders)}")
        
        if not valid_numbers:
            raise ValueError("no_valid_numbers")
        
        deleted_tasks = []
        for num in valid_numbers:
            reminder_id, task, remind_at = reminders[num-1]
            self.repository.delete_reminder(reminder_id)
            deleted_tasks.append(f"{num}. {task}")
        
        self.repository.add_history(user_id, "delete_multiple", f"Удалено {len(deleted_tasks)} напоминаний")
        
        if len(deleted_tasks) == 1:
            return "✅ Напоминание удалено:\n" + deleted_tasks[0]
        else:
            return f"✅ Удалено {len(deleted_tasks)} напоминаний:\n" + "\n".join(deleted_tasks)
    
    def handle_reminder_action(self, user_id: int, action: str, reminder_id: int) -> Tuple[str, str, datetime]:
        reminder = self.repository.get_reminder(reminder_id)
        if not reminder:
            raise ValueError("reminder_not_found")
        
        _, _, task, remind_at = reminder
        
        if action == "postpone":
            new_time = datetime.now() + timedelta(minutes=10)
            self.repository.postpone_reminder(reminder_id, new_time)
            self.repository.add_history(user_id, "postpone", task)
            return "postpone", task, new_time
        
        elif action == "done":
            self.repository.update_reminder_status(reminder_id, "done")
            self.repository.add_history(user_id, "done", task)
            return "done", task, None
        
        elif action == "delete":
            self.repository.delete_reminder(reminder_id)
            self.repository.add_history(user_id, "delete", task)
            return "delete", task, None