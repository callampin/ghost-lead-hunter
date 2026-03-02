import os
import random
import time
from datetime import datetime
from typing import Optional

from playwright.sync_api import sync_playwright, Browser, Page, Playwright


class TwitterScraper:
    def __init__(self):
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.keywords = self._parse_keywords()
        self.headless = os.getenv("HEADLESS", "true").lower() == "true"

    def _parse_keywords(self) -> list[str]:
        raw = os.getenv("TWITTER_KEYWORDS", "need tool,looking for software,automate,startup")
        return [s.strip() for s in raw.split(",")]

    def start(self) -> None:
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=self.headless)
        context = self.browser.new_context(
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        )
        self.page = context.new_page()

    def stop(self) -> None:
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()

    def fetch_recent_tweets(self, limit: int = 20) -> list:
        if not self.page:
            self.start()
        
        leads = []
        
        try:
            search_query = " OR ".join(self.keywords)
            url = f"https://twitter.com/search?q={search_query}&src=typed_query&f=live"
            
            self.page.goto(url, timeout=30000)
            time.sleep(random.uniform(3, 6))
            
            tweets = self.page.query_selector_all('article[data-testid="tweet"]')
            
            for tweet in tweets[:limit]:
                try:
                    author_elem = tweet.query_selector('div[data-testid="User-Name"]')
                    author = author_elem.inner_text().split("\n")[0] if author_elem else "unknown"
                    
                    text_elem = tweet.query_selector('div[data-testid="tweetText"]')
                    text = text_elem.inner_text() if text_elem else ""
                    
                    time_elem = tweet.query_selector('time')
                    created_at = datetime.now()
                    if time_elem:
                        dt = time_elem.get_attribute("datetime")
                        if dt:
                            created_at = datetime.fromisoformat(dt.replace("Z", "+00:00"))
                    
                    link_elem = tweet.query_selector('a[href*="/status/"]')
                    tweet_id = ""
                    url = ""
                    if link_elem:
                        href = link_elem.get_attribute("href")
                        tweet_id = href.split("/")[-1] if href else ""
                        url = f"https://twitter.com{href}"
                    
                    if text and len(text) > 20:
                        from src.models.lead import Lead, Platform
                        
                        lead = Lead(
                            id=f"tw_{tweet_id}",
                            platform=Platform.TWITTER,
                            text=text[:5000],
                            author=author,
                            url=url,
                            created_at=created_at,
                            score=0.0,
                            reasoning="",
                            intent_level="low",
                        )
                        leads.append(lead)
                        
                except Exception as e:
                    continue
                    
                time.sleep(random.uniform(1, 2))
                
        except Exception as e:
            print(f"Twitter scraper error: {e}")
            
        return leads

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()


def get_twitter_scraper() -> TwitterScraper:
    return TwitterScraper()
