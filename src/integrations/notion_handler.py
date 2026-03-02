import os
from typing import Optional

from notion_client import Client

from src.models.lead import Lead


class NotionHandler:
    def __init__(self):
        self.api_key = os.getenv("NOTION_API_KEY")
        self.database_id = os.getenv("NOTION_DATABASE_ID")
        
        if not self.api_key or not self.database_id:
            raise ValueError("NOTION_API_KEY and NOTION_DATABASE_ID required")
        
        self.client = Client(auth=self.api_key)

    def export_lead(self, lead: Lead) -> Optional[str]:
        if not lead.is_grade_a():
            return None
        
        if not lead.draft_email:
            lead.draft_email = "No email generated"
        
        try:
            page = self.client.pages.create(
                parent={"database_id": self.database_id},
                properties={
                    "Name": {
                        "title": [
                            {
                                "text": {
                                    "content": f"[{lead.platform.value.upper()}] {lead.author}"
                                }
                            }
                        ]
                    },
                    "Platform": {
                        "select": {
                            "name": lead.platform.value
                        }
                    },
                    "Score": {
                        "number": lead.score
                    },
                    "Intent Level": {
                        "select": {
                            "name": lead.intent_level.value
                        }
                    },
                    "Author": {
                        "rich_text": [
                            {
                                "text": {
                                    "content": lead.author
                                }
                            }
                        ]
                    },
                    "URL": {
                        "url": lead.url
                    },
                    "Reasoning": {
                        "rich_text": [
                            {
                                "text": {
                                    "content": lead.reasoning
                                }
                            }
                        ]
                    },
                    "Draft Email": {
                        "rich_text": [
                            {
                                "text": {
                                    "content": lead.draft_email
                                }
                            }
                        ]
                    },
                },
                children=[
                    {
                        "object": "block",
                        "type": "heading_2",
                        "heading_2": {
                            "rich_text": [
                                {
                                    "text": {
                                        "content": "Original Text"
                                    }
                                }
                            ]
                        }
                    },
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [
                                {
                                    "text": {
                                        "content": lead.text
                                    }
                                }
                            ]
                        }
                    }
                ]
            )
            
            return page["id"]
            
        except Exception as e:
            print(f"Notion export error: {e}")
            return None


def get_notion_handler() -> NotionHandler:
    return NotionHandler()
