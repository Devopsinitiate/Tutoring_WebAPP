# backend/users/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, Parent, Tutor


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Create Parent or Tutor profile when user is created"""
    if created:
        if instance.role == 'parent':
            Parent.objects.get_or_create(user=instance)
        elif instance.role == 'tutor':
            Tutor.objects.get_or_create(
                user=instance,
                defaults={
                    'bio': '',
                    'hourly_rate': 20.00,
                    'subjects': [],
                    'availability': {}
                }
            )