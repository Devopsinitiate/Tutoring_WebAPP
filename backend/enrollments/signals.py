# backend/enrollments/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Enrollment, ProgressUpdate


@receiver(post_save, sender=Enrollment)
def enrollment_created(sender, instance, created, **kwargs):
    """Handle enrollment creation"""
    if created:
        # TODO: Send notification to parent and tutor
        # TODO: Create Google Classroom if needed
        pass


@receiver(post_save, sender=ProgressUpdate)
def progress_update_created(sender, instance, created, **kwargs):
    """Handle progress update creation"""
    if created:
        # TODO: Send notification to parent
        instance.parent_notified = True
        instance.save(update_fields=['parent_notified'])