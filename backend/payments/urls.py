# backend/payments/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PaymentViewSet, SubscriptionViewSet, InvoiceViewSet,
    PaymentMethodViewSet, RefundViewSet, TransactionViewSet
)
from .webhooks import stripe_webhook

router = DefaultRouter()
router.register(r'payments', PaymentViewSet, basename='payment')
router.register(r'subscriptions', SubscriptionViewSet, basename='subscription')
router.register(r'invoices', InvoiceViewSet, basename='invoice')
router.register(r'payment-methods', PaymentMethodViewSet, basename='payment-method')
router.register(r'refunds', RefundViewSet, basename='refund')
router.register(r'transactions', TransactionViewSet, basename='transaction')

urlpatterns = [
    path('webhooks/stripe/', stripe_webhook, name='stripe-webhook'),
    path('', include(router.urls)),
]