import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional

class ReminderRepository:
    def __init__(self, db_path: str = 'reminders.db'):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                task TEXT,
                created_at DATETIME,
                remind_at DATETIME,
                status TEXT DEFAULT 'active'
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                command TEXT,
                task_text TEXT,
                executed_at DATETIME
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _get_connection(self):
        return sqlite3.connect(self.db_path, detect_types=sqlite3.PARSE_DECLTYPES)
    
    def add_reminder(self, user_id: int, task: str, remind_at: datetime) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO reminders (user_id, task, created_at, remind_at) VALUES (?, ?, ?, ?)",
            (user_id, task, datetime.now(), remind_at)
        )
        reminder_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return reminder_id
    
    def get_reminder(self, reminder_id: int) -> Optional[Tuple]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, user_id, task, remind_at FROM reminders WHERE id = ?", (reminder_id,))
        result = cursor.fetchone()
        conn.close()
        return result
    
    def get_active_reminders(self, user_id: int) -> List[Tuple]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, task, remind_at FROM reminders WHERE user_id = ? AND status = 'active' AND remind_at > ? ORDER BY remind_at",
            (user_id, datetime.now())
        )
        results = cursor.fetchall()
        conn.close()
        return results
    
    def update_reminder_status(self, reminder_id: int, status: str):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE reminders SET status = ? WHERE id = ?", (status, reminder_id))
        conn.commit()
        conn.close()
    
    def postpone_reminder(self, reminder_id: int, new_time: datetime):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE reminders SET remind_at = ?, status = 'active' WHERE id = ?", (new_time, reminder_id))
        conn.commit()
        conn.close()
    
    def delete_reminder(self, reminder_id: int):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
        conn.commit()
        conn.close()
    
    def add_history(self, user_id: int, command: str, task_text: str = ""):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO history (user_id, command, task_text, executed_at) VALUES (?, ?, ?, ?)",
            (user_id, command, task_text, datetime.now())
        )
        conn.commit()
        conn.close()