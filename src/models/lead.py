from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Platform(str, Enum):
    REDDIT = "reddit"
    TWITTER = "twitter"


class IntentLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Lead(BaseModel):
    id: str = Field(..., description="Unique identifier from platform")
    platform: Platform = Field(..., description="Source platform")
    text: str = Field(..., description="Original post/comment text")
    author: str = Field(..., description="Username of the author")
    url: str = Field(..., description="Permalink to the post")
    created_at: datetime = Field(..., description="Post creation timestamp")
    score: float = Field(ge=0, le=10, description="Purchase intent score 0-10")
    reasoning: str = Field(..., description="Explanation for the score")
    intent_level: IntentLevel = Field(..., description="Categorized intent")
    draft_email: Optional[str] = Field(None, description="Generated cold email")
    notion_page_id: Optional[str] = Field(None, description="Notion page ID if exported")
    processed_at: Optional[datetime] = Field(None, description="When lead was processed")

    @field_validator("text", mode="before")
    @classmethod
    def truncate_text(cls, v: str) -> str:
        if v and len(v) > 5000:
            return v[:5000] + "..."
        return v

    def is_grade_a(self) -> bool:
        return self.score > 8.0

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": "t3_abc123",
                    "platform": "reddit",
                    "text": "Looking for a tool to automate my cold emails...",
                    "author": "techstartup_founder",
                    "url": "https://reddit.com/r/SaaS/comments/abc123",
                    "created_at": "2024-01-15T10:30:00",
                    "score": 8.5,
                    "reasoning": "Clear pain point expressed with budget indication",
                    "intent_level": "high",
                    "draft_email": "Hi techstartup_founder, I noticed you're looking...",
                }
            ]
        }
    }


class GeminiAnalysisResult(BaseModel):
    score: float = Field(ge=0, le=10)
    reasoning: str
    intent_level: IntentLevel
    draft_email: Optional[str] = None
