import aiosqlite
import logging
from pathlib import Path
from typing import List, Dict, Optional
from domain.entities.lead import Lead
from domain.interfaces.repository import ILeadRepository, IChatHistoryRepository

logger = logging.getLogger(__name__)


class SqliteRepository(ILeadRepository, IChatHistoryRepository):
    def __init__(self, db_path: str = "data/leads.db"):
        self.db_path = Path(db_path)
        self._db: Optional[aiosqlite.Connection] = None

    async def init_db(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self.db_path)
        self._db.row_factory = aiosqlite.Row
        await self._db.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                lead_id TEXT PRIMARY KEY,
                telegram_user_id INTEGER,
                telegram_username TEXT,
                telegram_chat_id INTEGER,
                telegram_first_name TEXT,
                telegram_last_name TEXT,
                telegram_language_code TEXT,
                name TEXT,
                contact TEXT,
                service_interested TEXT,
                budget TEXT,
                timeline TEXT,
                extra_details TEXT,
                status TEXT,
                created_at TIMESTAMP,
                submitted_at TIMESTAMP
            )
        """)
        await self._db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_user_id INTEGER,
                role TEXT,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await self._db.execute(
            "CREATE INDEX IF NOT EXISTS idx_leads_telegram_user_id ON leads(telegram_user_id)"
        )
        await self._db.execute(
            "CREATE INDEX IF NOT EXISTS idx_messages_telegram_user_id ON messages(telegram_user_id)"
        )
        await self._db.commit()
        logger.info("Database initialized successfully.")

    async def close(self):
        if self._db:
            await self._db.close()
            self._db = None

    async def get_lead_by_user_id(self, telegram_user_id: int) -> Optional[Lead]:
        cursor = await self._db.execute(
            "SELECT * FROM leads WHERE telegram_user_id = ? ORDER BY created_at DESC LIMIT 1",
            (telegram_user_id,),
        )
        row = await cursor.fetchone()
        if not row:
            return None
        return Lead(**dict(row))

    async def save_lead(self, lead: Lead) -> None:
        await self._db.execute(
            """
            INSERT OR REPLACE INTO leads (
                lead_id, telegram_user_id, telegram_username, telegram_chat_id,
                telegram_first_name, telegram_last_name, telegram_language_code,
                name, contact, service_interested, budget, timeline, extra_details,
                status, created_at, submitted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lead.lead_id, lead.telegram_user_id, lead.telegram_username, lead.telegram_chat_id,
                lead.telegram_first_name, lead.telegram_last_name, lead.telegram_language_code,
                lead.name, lead.contact, lead.service_interested, lead.budget, lead.timeline,
                lead.extra_details, lead.status, lead.created_at, lead.submitted_at,
            ),
        )
        await self._db.commit()

    async def get_chat_history(self, telegram_user_id: int) -> List[Dict[str, str]]:
        cursor = await self._db.execute(
            "SELECT role, content FROM messages WHERE telegram_user_id = ? ORDER BY id ASC",
            (telegram_user_id,),
        )
        rows = await cursor.fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in rows]

    async def add_chat_message(self, telegram_user_id: int, role: str, content: str) -> None:
        await self._db.execute(
            "INSERT INTO messages (telegram_user_id, role, content) VALUES (?, ?, ?)",
            (telegram_user_id, role, content),
        )
        await self._db.commit()

    async def clear_chat_history(self, telegram_user_id: int) -> None:
        await self._db.execute(
            "DELETE FROM messages WHERE telegram_user_id = ?", (telegram_user_id,)
        )
        await self._db.commit()

    # ── Admin helpers ──

    async def get_failed_leads(self) -> List[Lead]:
        cursor = await self._db.execute(
            "SELECT * FROM leads WHERE status = 'failed'"
        )
        rows = await cursor.fetchall()
        return [Lead(**dict(row)) for row in rows]

    async def get_stats(self) -> List[tuple]:
        cursor = await self._db.execute(
            "SELECT status, COUNT(*) FROM leads GROUP BY status"
        )
        return await cursor.fetchall()
