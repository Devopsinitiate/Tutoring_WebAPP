# backend/enrollments/apps.py

from django.apps import AppConfig


class EnrollmentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'enrollments'
    verbose_name = 'Enrollment Management'
    
    def ready(self):
        import enrollments.signals