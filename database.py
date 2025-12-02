import sqlite3
import aiosqlite
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from contextlib import asynccontextmanager
import asyncio

class Database:
    def __init__(self, db_path: str = "reminders.db"):
        self.db_path = db_path
    
    async def connect(self):
        """Подключение к SQLite (асинхронное)"""
        self.connection = await aiosqlite.connect(self.db_path)
        await self._init_tables()
    
    async def close(self):
        """Закрытие соединения"""
        if hasattr(self, 'connection'):
            await self.connection.close()
    
    async def _init_tables(self):
        """Инициализация таблиц"""
        await self.connection.execute('''
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                remind_at TIMESTAMP NOT NULL,
                status TEXT DEFAULT 'active',
                chat_id INTEGER,
                message_id INTEGER
            )
        ''')
        
        await self.connection.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                command TEXT NOT NULL,
                task_text TEXT,
                executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Создаем индексы
        await self.connection.execute('CREATE INDEX IF NOT EXISTS idx_reminders_user_status ON reminders(user_id, status)')
        await self.connection.execute('CREATE INDEX IF NOT EXISTS idx_reminders_remind_at ON reminders(remind_at)')
        await self.connection.execute('CREATE INDEX IF NOT EXISTS idx_history_user ON history(user_id)')
        
        await self.connection.commit()
    
    async def add_reminder(self, user_id: int, task: str, remind_at: datetime, 
                          chat_id: int = None, message_id: int = None) -> int:
        cursor = await self.connection.execute('''
            INSERT INTO reminders (user_id, task, remind_at, chat_id, message_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, task, remind_at, chat_id, message_id))
        await self.connection.commit()
        return cursor.lastrowid
    
    async def get_reminder(self, reminder_id: int) -> Optional[Dict]:
        cursor = await self.connection.execute_fetchall('''
            SELECT id, user_id, task, created_at, remind_at, status, chat_id, message_id
            FROM reminders WHERE id = ?
        ''', (reminder_id,))
        return cursor[0] if cursor else None
    
    async def get_active_reminders(self, user_id: int) -> List[Dict]:
        cursor = await self.connection.execute_fetchall('''
            SELECT id, task, remind_at, chat_id, message_id
            FROM reminders 
            WHERE user_id = ? AND status = 'active' AND remind_at > datetime('now')
            ORDER BY remind_at
        ''', (user_id,))
        return cursor
    
    async def get_due_reminders(self) -> List[Dict]:
        cursor = await self.connection.execute_fetchall('''
            SELECT id, user_id, task, chat_id, message_id
            FROM reminders 
            WHERE status = 'active' AND remind_at <= datetime('now')
        ''')
        return cursor
    
    async def update_reminder_status(self, reminder_id: int, status: str):
        await self.connection.execute('''
            UPDATE reminders SET status = ? WHERE id = ?
        ''', (status, reminder_id))
        await self.connection.commit()
    
    async def update_message_ids(self, reminder_id: int, chat_id: int, message_id: int):
        await self.connection.execute('''
            UPDATE reminders SET chat_id = ?, message_id = ? WHERE id = ?
        ''', (chat_id, message_id, reminder_id))
        await self.connection.commit()
    
    async def postpone_reminder(self, reminder_id: int, new_time: datetime):
        await self.connection.execute('''
            UPDATE reminders 
            SET remind_at = ?, status = 'active' 
            WHERE id = ?
        ''', (new_time, reminder_id))
        await self.connection.commit()
    
    async def delete_reminder(self, reminder_id: int):
        await self.connection.execute('DELETE FROM reminders WHERE id = ?', (reminder_id,))
        await self.connection.commit()
    
    async def delete_user_reminders(self, user_id: int, reminder_ids: List[int]):
        # Преобразуем список в строку для SQL
        ids_str = ','.join(map(str, reminder_ids))
        await self.connection.execute(f'''
            DELETE FROM reminders 
            WHERE user_id = ? AND id IN ({ids_str})
        ''', (user_id,))
        await self.connection.commit()
    
    async def add_history(self, user_id: int, command: str, task_text: str = ""):
        await self.connection.execute('''
            INSERT INTO history (user_id, command, task_text)
            VALUES (?, ?, ?)
        ''', (user_id, command, task_text))
        await self.connection.commit()
    
    async def get_user_history(self, user_id: int, limit: int = 50) -> List[Dict]:
        cursor = await self.connection.execute_fetchall('''
            SELECT command, task_text, executed_at
            FROM history 
            WHERE user_id = ?
            ORDER BY executed_at DESC
            LIMIT ?
        ''', (user_id, limit))
        return cursor
    
    async def get_user_stats(self, user_id: int) -> Dict:
        cursor = await self.connection.execute_fetchall('''
            SELECT 
                COUNT(*) as total_reminders,
                SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) as active,
                MIN(created_at) as first_reminder,
                MAX(created_at) as last_reminder
            FROM reminders 
            WHERE user_id = ?
        ''', (user_id,))
        return cursor[0] if cursor else {}
    
    async def cleanup_old_data(self, days: int = 30):
        await self.connection.execute('''
            DELETE FROM reminders 
            WHERE status = 'done' 
            AND julianday('now') - julianday(created_at) > ?
        ''', (days,))
        
        await self.connection.execute('''
            DELETE FROM history 
            WHERE julianday('now') - julianday(executed_at) > ?
        ''', (days,))
        
        await self.connection.commit()

# Глобальный экземпляр базы данных
db = Database()