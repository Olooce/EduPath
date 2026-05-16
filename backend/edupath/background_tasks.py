import threading
import time
import logging
from django.db import models
from .models import Story
from .services import StoryService

logger = logging.getLogger(__name__)

def run_background_analysis():
    """
    Finds stories that are completed but missing analysis or tips,
    and performs the analysis.
    """
    # Wait a bit for the server to fully start
    time.sleep(5)
    
    logger.info("Starting background story analysis...")
    
    try:
        # Stories that are completed but missing analysis, tips, or progress analysis
        pending_stories = Story.objects.filter(status='completed').filter(
            (models.Q(analysis__isnull=True) | models.Q(analysis='')) |
            (models.Q(tips__isnull=True) | models.Q(tips='')) |
            (models.Q(progress_analysis__isnull=True) | models.Q(progress_analysis=''))
        )
        
        count = pending_stories.count()
        if count == 0:
            logger.info("No stories found needing analysis.")
            return

        logger.info(f"Found {count} stories needing analysis. Starting...")
        
        service = StoryService()
        for story in pending_stories:
            try:
                logger.info(f"Analyzing story: {story.title} (ID: {story.id})")
                service.analyze_writing(story.id)
                # Small wait to not overwhelm the LLM server
                time.sleep(2)
            except Exception as e:
                logger.error(f"Error analyzing story {story.id}: {e}")
                
        logger.info("Background story analysis completed.")
        
    except Exception as e:
        logger.error(f"Fatal error in background analysis task: {e}")

def start_analysis_worker():
    """
    Starts the analysis worker in a separate thread.
    """
    thread = threading.Thread(target=run_background_analysis, daemon=True)
    thread.start()
