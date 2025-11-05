import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tutoring_platform.settings')
import django
django.setup()
from django.conf import settings
print('\n'.join(settings.INSTALLED_APPS))
