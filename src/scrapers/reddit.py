import os
import random
import time
from datetime import datetime
from typing import Optional

import praw

from src.models.lead import Lead, Platform


class RedditScraper:
    def __init__(self):
        self.reddit = praw.Reddit(
            client_id=os.getenv("REDDIT_CLIENT_ID"),
            client_secret=os.getenv("REDDIT_CLIENT_SECRET"),
            user_agent=os.getenv("REDDIT_USER_AGENT", "GhostLeadHunter/1.0"),
        )
        self.subreddits = self._parse_subreddits()
        self.min_score = int(os.getenv("REDDIT_MIN_SCORE", "5"))

    def _parse_subreddits(self) -> list[str]:
        raw = os.getenv("REDDIT_SUBREDDITS", "SaaS,SideProject,automation")
        return [s.strip() for s in raw.split(",")]

    def fetch_recent_posts(self, limit: int = 25) -> list[Lead]:
        leads = []
        combined = "+".join(self.subreddits)
        
        try:
            subreddit = self.reddit.subreddit(combined)
            
            for post in subreddit.new(limit=limit):
                if post.score < self.min_score:
                    continue
                
                text = post.title
                if post.is_self and post.selftext:
                    text += f"\n\n{post.selftext}"
                
                lead = Lead(
                    id=f"t3_{post.id}",
                    platform=Platform.REDDIT,
                    text=text[:5000],
                    author=str(post.author),
                    url=f"https://reddit.com{post.permalink}",
                    created_at=datetime.fromtimestamp(post.created_utc),
                    score=0.0,
                    reasoning="",
                    intent_level="low",
                )
                leads.append(lead)
                
                time.sleep(random.uniform(0.5, 1.5))
                
        except Exception as e:
            print(f"Reddit scraper error: {e}")
            
        return leads


def get_reddit_scraper() -> RedditScraper:
    return RedditScraper()
