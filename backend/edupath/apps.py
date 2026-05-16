import atexit
import os
from django.apps import AppConfig
from django.conf import settings


class EdupathConfig(AppConfig):
    name = 'edupath'

    @property
    def verbose_name(self):
        return getattr(settings, 'APP_DISPLAY_NAME', 'EduPath')

    def ready(self):
        if not settings.OLLAMA_MANAGED:
            return

        if os.environ.get('RUN_MAIN') != 'true':
            return

        try:
            from .ollama_manager import OllamaManager
            OllamaManager.start()
            atexit.register(OllamaManager.stop)
            
            # Start background tasks
            from .background_tasks import start_analysis_worker
            start_analysis_worker()
        except Exception:
            pass
