# backend/sessions/apps.py

from django.apps import AppConfig


class SessionsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    # Use a unique label to avoid conflict with django.contrib.sessions
    name = 'sessions'
    label = 'tutoring_sessions'
    verbose_name = 'Session Management'
    
    def ready(self):
        import sessions.signals