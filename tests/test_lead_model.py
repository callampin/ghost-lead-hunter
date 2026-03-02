import os
import sqlite3
import tempfile
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

os.environ["GEMINI_API_KEY"] = "test-key"
os.environ["NOTION_API_KEY"] = "test-notion"
os.environ["NOTION_DATABASE_ID"] = "test-db"


class TestLeadModel:
    def test_lead_creation(self):
        from src.models.lead import Lead, Platform, IntentLevel
        
        lead = Lead(
            id="t3_test123",
            platform=Platform.REDDIT,
            text="Looking for a tool to automate my emails",
            author="testuser",
            url="https://reddit.com/r/test/comments/test123",
            created_at=datetime.now(),
            score=8.5,
            reasoning="Clear purchase intent",
            intent_level=IntentLevel.HIGH,
        )
        
        assert lead.id == "t3_test123"
        assert lead.platform == Platform.REDDIT
        assert lead.score == 8.5
        assert lead.is_grade_a() is True

    def test_lead_is_not_grade_a(self):
        from src.models.lead import Lead, Platform, IntentLevel
        
        lead = Lead(
            id="t3_test456",
            platform=Platform.REDDIT,
            text="Just curious about tools",
            author="curioususer",
            url="https://reddit.com/r/test/comments/test456",
            created_at=datetime.now(),
            score=3.0,
            reasoning="No clear intent",
            intent_level=IntentLevel.LOW,
        )
        
        assert lead.is_grade_a() is False

    def test_lead_text_truncation(self):
        from src.models.lead import Lead, Platform, IntentLevel
        
        long_text = "a" * 6000
        lead = Lead(
            id="t3_test789",
            platform=Platform.TWITTER,
            text=long_text,
            author="testuser",
            url="https://twitter.com/user/status/123",
            created_at=datetime.now(),
            score=5.0,
            reasoning="Test",
            intent_level=IntentLevel.MEDIUM,
        )
        
        assert len(lead.text) == 5003
        assert lead.text.endswith("...")


class TestSQLiteManager:
    @pytest.fixture
    def temp_db(self):
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        yield path
        os.unlink(path)

    def test_init_db(self, temp_db):
        from src.db.sqlite_manager import SQLiteManager
        
        db = SQLiteManager(temp_db)
        
        conn = sqlite3.connect(temp_db)
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        assert "leads" in tables
        assert "scraping_state" in tables

    def test_save_and_exists(self, temp_db):
        from src.db.sqlite_manager import SQLiteManager
        from src.models.lead import Lead, Platform, IntentLevel
        
        db = SQLiteManager(temp_db)
        
        lead = Lead(
            id="t3_unique123",
            platform=Platform.REDDIT,
            text="Test lead",
            author="testuser",
            url="https://reddit.com/test",
            created_at=datetime.now(),
            score=8.0,
            reasoning="Test",
            intent_level=IntentLevel.HIGH,
        )
        
        assert db.exists(lead.id) is False
        result = db.save_lead(lead)
        assert result is True
        assert db.exists(lead.id) is True

    def test_duplicate_not_saved(self, temp_db):
        from src.db.sqlite_manager import SQLiteManager
        from src.models.lead import Lead, Platform, IntentLevel
        
        db = SQLiteManager(temp_db)
        
        lead = Lead(
            id="t3_dup123",
            platform=Platform.REDDIT,
            text="Duplicate test",
            author="testuser",
            url="https://reddit.com/test",
            created_at=datetime.now(),
            score=7.0,
            reasoning="Test",
            intent_level=IntentLevel.MEDIUM,
        )
        
        db.save_lead(lead)
        result = db.save_lead(lead)
        
        assert result is False

    def test_update_notion_id(self, temp_db):
        from src.db.sqlite_manager import SQLiteManager
        from src.models.lead import Lead, Platform, IntentLevel
        
        db = SQLiteManager(temp_db)
        
        lead = Lead(
            id="t3_notion123",
            platform=Platform.REDDIT,
            text="Test",
            author="testuser",
            url="https://reddit.com/test",
            created_at=datetime.now(),
            score=9.0,
            reasoning="Test",
            intent_level=IntentLevel.HIGH,
        )
        
        db.save_lead(lead)
        db.update_lead_notion_id(lead.id, "notion-page-123")
        
        grade_a = db.get_grade_a_leads()
        assert len(grade_a) == 0


class TestGeminiClient:
    @patch("src.brain.gemini_client.genai.GenerativeModel")
    def test_analyze_intent_high(self, mock_model):
        mock_response = MagicMock()
        mock_response.text = '{"score": 9.0, "reasoning": "Clear need", "intent_level": "high", "draft_email": "Hi there..."}'
        mock_model.return_value.generate_content.return_value = mock_response
        
        from src.brain.gemini_client import GeminiClient
        from src.models.lead import IntentLevel
        
        client = GeminiClient(api_key="test-key")
        result = client.analyze_intent("I need a tool for my startup")
        
        assert result.score == 9.0
        assert result.intent_level == IntentLevel.HIGH
        assert result.draft_email is not None

    @patch("src.brain.gemini_client.genai.GenerativeModel")
    def test_analyze_intent_low(self, mock_model):
        mock_response = MagicMock()
        mock_response.text = '{"score": 2.0, "reasoning": "Just curious", "intent_level": "low"}'
        mock_model.return_value.generate_content.return_value = mock_response
        
        from src.brain.gemini_client import GeminiClient
        from src.models.lead import IntentLevel
        
        client = GeminiClient(api_key="test-key")
        result = client.analyze_intent("What is this?")
        
        assert result.score == 2.0
        assert result.intent_level == IntentLevel.LOW


class TestNotionHandler:
    @patch("src.integrations.notion_handler.Client")
    def test_export_lead_grade_a(self, mock_client):
        mock_client.return_value.pages.create.return_value = {"id": "page-123"}
        
        from src.integrations.notion_handler import NotionHandler
        from src.models.lead import Lead, Platform, IntentLevel
        
        handler = NotionHandler()
        
        lead = Lead(
            id="t3_notion_test",
            platform=Platform.REDDIT,
            text="I need this now",
            author="buyer123",
            url="https://reddit.com/test",
            created_at=datetime.now(),
            score=9.5,
            reasoning="Ready to buy",
            intent_level=IntentLevel.HIGH,
            draft_email="Hi, I'd like to buy...",
        )
        
        page_id = handler.export_lead(lead)
        
        assert page_id == "page-123"
        mock_client.return_value.pages.create.assert_called_once()

    def test_export_lead_below_threshold(self):
        from src.integrations.notion_handler import NotionHandler
        from src.models.lead import Lead, Platform, IntentLevel
        
        with patch("src.integrations.notion_handler.Client"):
            handler = NotionHandler()
            
            lead = Lead(
                id="t3_low_score",
                platform=Platform.REDDIT,
                text="Just looking",
                author="browser",
                url="https://reddit.com/test",
                created_at=datetime.now(),
                score=5.0,
                reasoning="Not urgent",
                intent_level=IntentLevel.LOW,
            )
            
            page_id = handler.export_lead(lead)
            
            assert page_id is None
