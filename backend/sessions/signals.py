# backend/sessions/signals.py

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import Session, Assignment


@receiver(post_save, sender=Session)
def session_created(sender, instance, created, **kwargs):
    """Handle session creation"""
    if created:
        # TODO: Create Google Meet link
        # TODO: Add to Google Calendar
        # TODO: Send notification to parent and learner
        pass


@receiver(pre_save, sender=Session)
def session_status_changed(sender, instance, **kwargs):
    """Handle session status changes"""
    if instance.pk:
        try:
            old_instance = Session.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                # TODO: Send notifications based on status change
                pass
        except Session.DoesNotExist:
            pass


@receiver(post_save, sender=Assignment)
def assignment_created(sender, instance, created, **kwargs):
    """Handle assignment creation"""
    if created:
        # TODO: Send notification to parent/learner
        # TODO: Sync with Google Classroom
        pass
