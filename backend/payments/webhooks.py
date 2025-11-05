# backend/payments/webhooks.py

from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
from .models import Payment, Subscription
from django.utils import timezone
import json
import logging

logger = logging.getLogger(__name__)


@csrf_exempt
@require_http_methods(["POST"])
def stripe_webhook(request):
    """Handle Stripe webhooks"""
    
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    
    # TODO: Verify webhook signature
    # import stripe
    # stripe.api_key = settings.STRIPE_SECRET_KEY
    # try:
    #     event = stripe.Webhook.construct_event(
    #         payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
    #     )
    # except ValueError:
    #     return HttpResponse(status=400)
    # except stripe.error.SignatureVerificationError:
    #     return HttpResponse(status=400)
    
    # For development, parse JSON directly
    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        return HttpResponse(status=400)
    
    event_type = event.get('type')
    
    # Handle different event types
    if event_type == 'payment_intent.succeeded':
        handle_payment_intent_succeeded(event['data']['object'])
    
    elif event_type == 'payment_intent.payment_failed':
        handle_payment_intent_failed(event['data']['object'])
    
    elif event_type == 'invoice.payment_succeeded':
        handle_invoice_payment_succeeded(event['data']['object'])
    
    elif event_type == 'invoice.payment_failed':
        handle_invoice_payment_failed(event['data']['object'])
    
    elif event_type == 'customer.subscription.created':
        handle_subscription_created(event['data']['object'])
    
    elif event_type == 'customer.subscription.updated':
        handle_subscription_updated(event['data']['object'])
    
    elif event_type == 'customer.subscription.deleted':
        handle_subscription_deleted(event['data']['object'])
    
    elif event_type == 'charge.refunded':
        handle_charge_refunded(event['data']['object'])
    
    else:
        logger.info(f"Unhandled event type: {event_type}")
    
    return JsonResponse({'status': 'success'})


def handle_payment_intent_succeeded(payment_intent):
    """Handle successful payment intent"""
    try:
        payment = Payment.objects.get(
            gateway_transaction_id=payment_intent['id']
        )
        payment.status = 'completed'
        payment.paid_at = timezone.now()
        payment.metadata = payment_intent
        payment.save()
        
        # Update enrollment status
        if payment.enrollment.status == 'pending_payment':
            payment.enrollment.status = 'active'
            payment.enrollment.save()
        
        # Create transaction record
        from .models import Transaction
        Transaction.objects.create(
            parent=payment.parent,
            enrollment=payment.enrollment,
            payment=payment,
            transaction_type='payment',
            amount=payment.amount,
            currency=payment.currency,
            description=f"Payment for {payment.enrollment.learner.full_name}",
            metadata=payment_intent
        )
        
        logger.info(f"Payment {payment.id} marked as completed")
        
    except Payment.DoesNotExist:
        logger.error(f"Payment not found for intent {payment_intent['id']}")


def handle_payment_intent_failed(payment_intent):
    """Handle failed payment intent"""
    try:
        payment = Payment.objects.get(
            gateway_transaction_id=payment_intent['id']
        )
        payment.status = 'failed'
        payment.failed_at = timezone.now()
        payment.failure_reason = payment_intent.get('last_payment_error', {}).get('message', 'Unknown error')
        payment.save()
        
        logger.info(f"Payment {payment.id} marked as failed")
        
    except Payment.DoesNotExist:
        logger.error(f"Payment not found for intent {payment_intent['id']}")


def handle_invoice_payment_succeeded(invoice):
    """Handle successful invoice payment"""
    try:
        from .models import Invoice as InvoiceModel
        invoice_obj = InvoiceModel.objects.get(
            invoice_number=invoice['number']
        )
        invoice_obj.status = 'paid'
        invoice_obj.paid_at = timezone.now()
        invoice_obj.save()
        
        logger.info(f"Invoice {invoice_obj.invoice_number} marked as paid")
        
    except InvoiceModel.DoesNotExist:
        logger.error(f"Invoice not found: {invoice['number']}")


def handle_invoice_payment_failed(invoice):
    """Handle failed invoice payment"""
    logger.info(f"Invoice payment failed: {invoice['number']}")


def handle_subscription_created(subscription):
    """Handle subscription creation"""
    try:
        sub_obj = Subscription.objects.get(
            gateway_subscription_id=subscription['id']
        )
        sub_obj.status = 'active'
        sub_obj.save()
        
        logger.info(f"Subscription {sub_obj.id} activated")
        
    except Subscription.DoesNotExist:
        logger.error(f"Subscription not found: {subscription['id']}")


def handle_subscription_updated(subscription):
    """Handle subscription updates"""
    try:
        sub_obj = Subscription.objects.get(
            gateway_subscription_id=subscription['id']
        )
        
        # Update status based on Stripe status
        stripe_status = subscription['status']
        if stripe_status == 'active':
            sub_obj.status = 'active'
        elif stripe_status == 'past_due':
            sub_obj.status = 'past_due'
            sub_obj.failed_payment_count += 1
        elif stripe_status == 'canceled':
            sub_obj.status = 'cancelled'
            sub_obj.cancelled_at = timezone.now()
        
        sub_obj.save()
        
        logger.info(f"Subscription {sub_obj.id} updated to status: {stripe_status}")
        
    except Subscription.DoesNotExist:
        logger.error(f"Subscription not found: {subscription['id']}")


def handle_subscription_deleted(subscription):
    """Handle subscription deletion/cancellation"""
    try:
        sub_obj = Subscription.objects.get(
            gateway_subscription_id=subscription['id']
        )
        sub_obj.status = 'cancelled'
        sub_obj.cancelled_at = timezone.now()
        sub_obj.save()
        
        logger.info(f"Subscription {sub_obj.id} cancelled")
        
    except Subscription.DoesNotExist:
        logger.error(f"Subscription not found: {subscription['id']}")


def handle_charge_refunded(charge):
    """Handle refund"""
    try:
        payment = Payment.objects.get(
            gateway_transaction_id=charge['payment_intent']
        )
        
        refund_amount = charge['amount_refunded'] / 100  # Stripe uses cents
        
        payment.status = 'refunded' if charge['refunded'] else 'partially_refunded'
        payment.refund_amount = refund_amount
        payment.refunded_at = timezone.now()
        payment.save()
        
        # Create transaction record
        from .models import Transaction
        Transaction.objects.create(
            parent=payment.parent,
            enrollment=payment.enrollment,
            payment=payment,
            transaction_type='refund',
            amount=-refund_amount,
            currency=payment.currency,
            description=f"Refund for payment {payment.invoice_number}",
            metadata=charge
        )
        
        logger.info(f"Refund processed for payment {payment.id}")
        
    except Payment.DoesNotExist:
        logger.error(f"Payment not found for charge {charge['id']}")