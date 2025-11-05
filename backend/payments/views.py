# backend/payments/views.py

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Sum, Q
from decimal import Decimal

from .models import (
    Payment, Subscription, Invoice, PaymentMethod,
    Refund, Transaction
)
from .serializers import (
    PaymentSerializer, PaymentCreateSerializer, PaymentIntentSerializer,
    SubscriptionSerializer, SubscriptionCreateSerializer,
    SubscriptionCancelSerializer, InvoiceSerializer,
    InvoiceCreateSerializer, PaymentMethodSerializer,
    PaymentMethodCreateSerializer, RefundSerializer,
    RefundRequestSerializer, RefundApprovalSerializer,
    TransactionSerializer, PaymentStatsSerializer,
    PaymentHistorySerializer
)
from users.permissions import IsParent, IsAdmin


class PaymentViewSet(viewsets.ModelViewSet):
    """ViewSet for Payments"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PaymentCreateSerializer
        elif self.action == 'create_intent':
            return PaymentIntentSerializer
        elif self.action == 'history':
            return PaymentHistorySerializer
        return PaymentSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return Payment.objects.all()
        elif user.role == 'parent':
            return Payment.objects.filter(parent__user=user)
        elif user.role == 'tutor':
            # Tutors can see payments for their enrollments
            return Payment.objects.filter(enrollment__tutor__user=user)
        
        return Payment.objects.none()
    
    def get_permissions(self):
        if self.action in ['create', 'create_intent']:
            return [IsAuthenticated(), IsParent() | IsAdmin()]
        return [IsAuthenticated()]
    
    @action(detail=False, methods=['post'])
    def create_intent(self, request):
        """Create payment intent (Stripe integration)"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # TODO: Implement Stripe payment intent creation
        # import stripe
        # stripe.api_key = settings.STRIPE_SECRET_KEY
        # intent = stripe.PaymentIntent.create(...)
        
        return Response({
            'message': 'Payment intent created',
            'client_secret': 'mock_client_secret_for_development'
        })
    
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Confirm payment (webhook handler updates this)"""
        payment = self.get_object()
        
        if payment.status != 'pending':
            return Response(
                {'error': 'Payment is not in pending status'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        payment.status = 'completed'
        payment.paid_at = timezone.now()
        payment.save()
        
        # Update enrollment status
        if payment.enrollment.status == 'pending_payment':
            payment.enrollment.status = 'active'
            payment.enrollment.save()
        
        return Response({'message': 'Payment confirmed successfully'})
    
    @action(detail=False, methods=['get'])
    def successful(self, request):
        """Get successful payments"""
        queryset = self.get_queryset().filter(status='completed')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending payments"""
        queryset = self.get_queryset().filter(status='pending')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def history(self, request):
        """Get payment history"""
        queryset = self.get_queryset().order_by('-created_at')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get payment statistics"""
        queryset = self.get_queryset()
        
        total_revenue = queryset.filter(status='completed').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')
        
        total_payments = queryset.count()
        successful = queryset.filter(status='completed').count()
        failed = queryset.filter(status='failed').count()
        
        total_refunds = queryset.filter(
            status__in=['refunded', 'partially_refunded']
        ).aggregate(total=Sum('refund_amount'))['total'] or Decimal('0.00')
        
        pending_amount = queryset.filter(status='pending').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')
        
        active_subscriptions = Subscription.objects.filter(
            parent__user=request.user,
            status='active'
        ).count() if request.user.role == 'parent' else 0
        
        stats = {
            'total_revenue': total_revenue,
            'total_payments': total_payments,
            'successful_payments': successful,
            'failed_payments': failed,
            'total_refunds': total_refunds,
            'pending_amount': pending_amount,
            'active_subscriptions': active_subscriptions
        }
        
        serializer = PaymentStatsSerializer(stats)
        return Response(serializer.data)


class SubscriptionViewSet(viewsets.ModelViewSet):
    """ViewSet for Subscriptions"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SubscriptionCreateSerializer
        elif self.action == 'cancel':
            return SubscriptionCancelSerializer
        return SubscriptionSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return Subscription.objects.all()
        elif user.role == 'parent':
            return Subscription.objects.filter(parent__user=user)
        elif user.role == 'tutor':
            return Subscription.objects.filter(enrollment__tutor__user=user)
        
        return Subscription.objects.none()
    
    def get_permissions(self):
        if self.action in ['create', 'cancel']:
            return [IsAuthenticated(), IsParent() | IsAdmin()]
        return [IsAuthenticated()]
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel subscription"""
        subscription = self.get_object()
        
        if subscription.status == 'cancelled':
            return Response(
                {'error': 'Subscription already cancelled'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        subscription.status = 'cancelled'
        subscription.cancelled_at = timezone.now()
        subscription.cancellation_reason = serializer.validated_data['cancellation_reason']
        
        if not serializer.validated_data['cancel_immediately']:
            # Let subscription continue until end of billing period
            subscription.auto_renew = False
        
        subscription.save()
        
        # TODO: Cancel in payment gateway (Stripe)
        
        return Response({'message': 'Subscription cancelled successfully'})
    
    @action(detail=True, methods=['post'])
    def pause(self, request, pk=None):
        """Pause subscription"""
        subscription = self.get_object()
        
        if subscription.status != 'active':
            return Response(
                {'error': 'Only active subscriptions can be paused'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        subscription.status = 'paused'
        subscription.pause_collection = True
        subscription.paused_at = timezone.now()
        subscription.save()
        
        return Response({'message': 'Subscription paused successfully'})
    
    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        """Resume paused subscription"""
        subscription = self.get_object()
        
        if subscription.status != 'paused':
            return Response(
                {'error': 'Subscription is not paused'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        subscription.status = 'active'
        subscription.pause_collection = False
        subscription.save()
        
        return Response({'message': 'Subscription resumed successfully'})
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get active subscriptions"""
        queryset = self.get_queryset().filter(status='active')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class InvoiceViewSet(viewsets.ModelViewSet):
    """ViewSet for Invoices"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return InvoiceCreateSerializer
        return InvoiceSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return Invoice.objects.all()
        elif user.role == 'parent':
            return Invoice.objects.filter(parent__user=user)
        
        return Invoice.objects.none()
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsAdmin()]
        return [IsAuthenticated()]
    
    @action(detail=True, methods=['post'])
    def send(self, request, pk=None):
        """Send invoice to parent"""
        invoice = self.get_object()
        
        if invoice.status == 'paid':
            return Response(
                {'error': 'Invoice already paid'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        invoice.status = 'sent'
        invoice.sent_at = timezone.now()
        invoice.save()
        
        # TODO: Send email with invoice
        
        return Response({'message': 'Invoice sent successfully'})
    
    @action(detail=True, methods=['post'])
    def mark_paid(self, request, pk=None):
        """Mark invoice as paid (admin only)"""
        if request.user.role != 'admin':
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        invoice = self.get_object()
        invoice.status = 'paid'
        invoice.paid_at = timezone.now()
        invoice.save()
        
        return Response({'message': 'Invoice marked as paid'})
    
    @action(detail=False, methods=['get'])
    def overdue(self, request):
        """Get overdue invoices"""
        queryset = self.get_queryset().filter(
            due_date__lt=timezone.now().date(),
            status__in=['sent', 'draft']
        )
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class PaymentMethodViewSet(viewsets.ModelViewSet):
    """ViewSet for Payment Methods"""
    permission_classes = [IsAuthenticated, IsParent | IsAdmin]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PaymentMethodCreateSerializer
        return PaymentMethodSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return PaymentMethod.objects.all()
        elif user.role == 'parent':
            return PaymentMethod.objects.filter(parent__user=user, is_active=True)
        
        return PaymentMethod.objects.none()
    
    @action(detail=True, methods=['post'])
    def set_default(self, request, pk=None):
        """Set payment method as default"""
        payment_method = self.get_object()
        payment_method.is_default = True
        payment_method.save()
        
        return Response({'message': 'Payment method set as default'})
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate payment method"""
        payment_method = self.get_object()
        
        if payment_method.is_default:
            return Response(
                {'error': 'Cannot deactivate default payment method'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        payment_method.is_active = False
        payment_method.save()
        
        return Response({'message': 'Payment method deactivated'})


class RefundViewSet(viewsets.ModelViewSet):
    """ViewSet for Refunds"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return RefundRequestSerializer
        elif self.action == 'approve':
            return RefundApprovalSerializer
        return RefundSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return Refund.objects.all()
        elif user.role == 'parent':
            return Refund.objects.filter(payment__parent__user=user)
        
        return Refund.objects.none()
    
    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsParent() | IsAdmin()]
        elif self.action == 'approve':
            return [IsAuthenticated(), IsAdmin()]
        return [IsAuthenticated()]
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsAdmin])
    def approve(self, request, pk=None):
        """Approve or reject refund request"""
        refund = self.get_object()
        
        if refund.status != 'pending':
            return Response(
                {'error': 'Refund is not in pending status'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        if serializer.validated_data['approved']:
            refund.status = 'processing'
            refund.approved_by = request.user
            
            # TODO: Process refund through gateway
            # After successful processing:
            # refund.status = 'completed'
            # refund.processed_at = timezone.now()
            # Update payment record
            
        else:
            refund.status = 'failed'
            refund.failed_reason = serializer.validated_data.get('notes', 'Rejected by admin')
        
        refund.save()
        
        return Response({'message': f"Refund {'approved' if serializer.validated_data['approved'] else 'rejected'}"})
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending refund requests (admin only)"""
        if request.user.role != 'admin':
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        queryset = Refund.objects.filter(status='pending')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for Transactions (read-only)"""
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return Transaction.objects.all()
        elif user.role == 'parent':
            return Transaction.objects.filter(parent__user=user)
        
        return Transaction.objects.none()
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Get recent transactions"""
        queryset = self.get_queryset().order_by('-created_at')[:20]
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)