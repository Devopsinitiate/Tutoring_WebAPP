# backend/tutoring_platform/celery.py

import os
from celery import Celery
from celery.schedules import crontab

# Set default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tutoring_platform.settings')

app = Celery('tutoring_platform')

# Load config from Django settings with CELERY namespace
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks in all installed apps
app.autodiscover_tasks()

# Celery Beat Schedule for Periodic Tasks
app.conf.beat_schedule = {
    'send-session-reminders': {
        'task': 'sessions.tasks.send_session_reminders',
        'schedule': crontab(minute='0', hour='*/1'),  # Every hour
    },
    'check-upcoming-sessions': {
        'task': 'sessions.tasks.check_upcoming_sessions',
        'schedule': crontab(minute='*/30'),  # Every 30 minutes
    },
    'send-progress-reports': {
        'task': 'enrollments.tasks.send_weekly_progress_reports',
        'schedule': crontab(day_of_week='monday', hour='9', minute='0'),  # Every Monday at 9 AM
    },
    'cleanup-expired-tokens': {
        'task': 'users.tasks.cleanup_expired_tokens',
        'schedule': crontab(hour='2', minute='0'),  # Daily at 2 AM
    },
}

# Celery Task Settings
app.conf.task_routes = {
    'payments.*': {'queue': 'payments'},
    'sessions.*': {'queue': 'sessions'},
    'enrollments.*': {'queue': 'enrollments'},
    'users.*': {'queue': 'users'},
}

app.conf.task_default_queue = 'default'
app.conf.task_default_exchange = 'default'
app.conf.task_default_routing_key = 'default'

@app.task(bind=True)
def debug_task(self):
    """Debug task to test Celery setup"""
    print(f'Request: {self.request!r}')
