import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.models.lead import IntentLevel, Lead, Platform


class SQLiteManager:
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = os.getenv("DB_PATH", "ghost_lead_hunter.db")
        
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS leads (
                    id TEXT PRIMARY KEY,
                    platform TEXT NOT NULL,
                    text TEXT NOT NULL,
                    author TEXT NOT NULL,
                    url TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    score REAL NOT NULL,
                    reasoning TEXT NOT NULL,
                    intent_level TEXT NOT NULL,
                    draft_email TEXT,
                    notion_page_id TEXT,
                    processed_at TEXT,
                    created_at_db TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS scraping_state (
                    platform TEXT PRIMARY KEY,
                    last_post_id TEXT,
                    last_checked TEXT
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_leads_platform ON leads(platform)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_leads_score ON leads(score)
            """)
            
            conn.commit()

    def exists(self, lead_id: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT 1 FROM leads WHERE id = ?",
                (lead_id,)
            )
            return cursor.fetchone() is not None

    def save_lead(self, lead: Lead) -> bool:
        if self.exists(lead.id):
            return False
        
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO leads (
                    id, platform, text, author, url, created_at,
                    score, reasoning, intent_level, draft_email,
                    notion_page_id, processed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lead.id,
                    lead.platform.value,
                    lead.text,
                    lead.author,
                    lead.url,
                    lead.created_at.isoformat(),
                    lead.score,
                    lead.reasoning,
                    lead.intent_level.value,
                    lead.draft_email,
                    lead.notion_page_id,
                    lead.processed_at.isoformat() if lead.processed_at else None,
                )
            )
            conn.commit()
        return True

    def update_lead_notion_id(self, lead_id: str, notion_page_id: str) -> None:
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE leads SET notion_page_id = ? WHERE id = ?",
                (notion_page_id, lead_id)
            )
            conn.commit()

    def get_state(self, platform: str) -> Optional[dict]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT last_post_id, last_checked FROM scraping_state WHERE platform = ?",
                (platform,)
            )
            row = cursor.fetchone()
            if row:
                return {
                    "last_post_id": row["last_post_id"],
                    "last_checked": row["last_checked"]
                }
            return None

    def update_state(self, platform: str, last_post_id: str) -> None:
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO scraping_state (platform, last_post_id, last_checked)
                VALUES (?, ?, ?)
                ON CONFLICT(platform) DO UPDATE SET
                    last_post_id = excluded.last_post_id,
                    last_checked = excluded.last_checked
                """,
                (platform, last_post_id, datetime.utcnow().isoformat())
            )
            conn.commit()

    def get_grade_a_leads(self, limit: int = 100) -> list[Lead]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT * FROM leads 
                WHERE score > 8 AND notion_page_id IS NULL
                ORDER BY score DESC
                LIMIT ?
                """,
                (limit,)
            )
            rows = cursor.fetchall()
            
            leads = []
            for row in rows:
                leads.append(Lead(
                    id=row["id"],
                    platform=Platform(row["platform"]),
                    text=row["text"],
                    author=row["author"],
                    url=row["url"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    score=row["score"],
                    reasoning=row["reasoning"],
                    intent_level=IntentLevel(row["intent_level"]),
                    draft_email=row["draft_email"],
                    notion_page_id=row["notion_page_id"],
                    processed_at=datetime.fromisoformat(row["processed_at"]) if row["processed_at"] else None,
                ))
            return leads
