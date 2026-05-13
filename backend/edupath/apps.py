from django.apps import AppConfig
from django.conf import settings


class EdupathConfig(AppConfig):
    name = 'edupath'

    @property
    def verbose_name(self):
        return getattr(settings, 'APP_DISPLAY_NAME', 'EduPath')
