import os
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from src.brain.base import get_llm_provider
from src.db.sqlite_manager import SQLiteManager
from src.integrations.notion_handler import NotionHandler
from src.models.lead import Lead
from src.scrapers.reddit import RedditScraper
from src.scrapers.twitter import TwitterScraper
from src.utils.logger import setup_logger


load_dotenv()

logger = setup_logger("ghost_lead_hunter")


class GhostLeadHunter:
    def __init__(self):
        self.db = SQLiteManager()
        self.llm = get_llm_provider()
        self.notion: Optional[NotionHandler] = None
        self.scan_interval = int(os.getenv("SCAN_INTERVAL_SECONDS", "300"))
        self.min_score_threshold = float(os.getenv("MIN_SCORE_THRESHOLD", "8.0"))
        
        self.enable_reddit = os.getenv("ENABLE_REDDIT", "true").lower() == "true"
        self.enable_twitter = os.getenv("ENABLE_TWITTER", "true").lower() == "true"
        self.enable_notion = os.getenv("ENABLE_NOTION", "true").lower() == "true"
        
        logger.info("GhostLeadHunter initialized")
        logger.info(f"Reddit: {self.enable_reddit}, Twitter: {self.enable_twitter}, Notion: {self.enable_notion}")

    def _init_notion(self) -> None:
        if self.enable_notion and not self.notion:
            try:
                self.notion = NotionHandler()
                logger.info("Notion handler initialized")
            except ValueError as e:
                logger.warning(f"Notion disabled: {e}")
                self.enable_notion = False

    def process_lead(self, lead: Lead) -> Lead:
        logger.info(f"Analyzing lead: {lead.id} from {lead.platform.value}")
        
        analysis = self.llm.analyze_intent(lead.text)
        
        lead.score = analysis.score
        lead.reasoning = analysis.reasoning
        lead.intent_level = analysis.intent_level
        lead.draft_email = analysis.draft_email
        lead.processed_at = datetime.utcnow()
        
        logger.info(f"Lead {lead.id} scored {lead.score}/10 ({lead.intent_level.value})")
        
        return lead

    def export_to_notion(self, lead: Lead) -> None:
        if not self.enable_notion or not self.notion:
            return
        
        if lead.is_grade_a():
            logger.info(f"Exporting Grade A lead {lead.id} to Notion")
            page_id = self.notion.export_lead(lead)
            if page_id:
                self.db.update_lead_notion_id(lead.id, page_id)
                logger.info(f"Exported lead {lead.id} to Notion: {page_id}")

    def scrape_reddit(self) -> list[Lead]:
        if not self.enable_reddit:
            return []
        
        try:
            scraper = RedditScraper()
            posts = scraper.fetch_recent_posts(limit=25)
            logger.info(f"Reddit: fetched {len(posts)} posts")
            return posts
        except Exception as e:
            logger.error(f"Reddit scraping failed: {e}")
            return []

    def scrape_twitter(self) -> list[Lead]:
        if not self.enable_twitter:
            return []
        
        try:
            with TwitterScraper() as scraper:
                tweets = scraper.fetch_recent_tweets(limit=20)
                logger.info(f"Twitter: fetched {len(tweets)} tweets")
                return tweets
        except Exception as e:
            logger.error(f"Twitter scraping failed: {e}")
            return []

    def run_cycle(self) -> None:
        logger.info("=" * 50)
        logger.info("Starting new scan cycle")
        
        all_leads = []
        
        all_leads.extend(self.scrape_reddit())
        
        time.sleep(random.uniform(10, 30))
        
        all_leads.extend(self.scrape_twitter())
        
        new_leads = 0
        processed_leads = 0
        grade_a_leads = 0
        
        for lead in all_leads:
            if self.db.exists(lead.id):
                continue
            
            new_leads += 1
            lead = self.process_lead(lead)
            
            if self.db.save_lead(lead):
                processed_leads += 1
                
                if lead.is_grade_a():
                    grade_a_leads += 1
                    self.export_to_notion(lead)
        
        logger.info(f"Cycle complete: {new_leads} new, {processed_leads} processed, {grade_a_leads} Grade A")

    def run(self) -> None:
        logger.info("Ghost Lead Hunter started")
        self._init_notion()
        
        try:
            while True:
                try:
                    self.run_cycle()
                except Exception as e:
                    logger.error(f"Cycle error: {e}")
                
                logger.info(f"Sleeping for {self.scan_interval}s")
                time.sleep(self.scan_interval)
                
        except KeyboardInterrupt:
            logger.info("Shutting down...")
            sys.exit(0)


def main() -> None:
    hunter = GhostLeadHunter()
    hunter.run()


if __name__ == "__main__":
    main()
