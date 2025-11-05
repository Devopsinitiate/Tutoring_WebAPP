# backend/payments/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Payment, Refund


@receiver(post_save, sender=Payment)
def payment_status_changed(sender, instance, created, **kwargs):
    """Handle payment status changes"""
    if not created:
        # Check if status changed to completed
        if instance.status == 'completed' and instance.enrollment.status == 'pending_payment':
            instance.enrollment.status = 'active'
            instance.enrollment.save()
            # TODO: Send payment confirmation email


@receiver(post_save, sender=Refund)
def refund_created(sender, instance, created, **kwargs):
    """Handle refund creation"""
    if created:
        # TODO: Send notification to admin for approval
        pass