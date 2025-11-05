# backend/payments/serializers.py

from rest_framework import serializers
from decimal import Decimal
from .models import (
    Payment, Subscription, Invoice, PaymentMethod,
    Refund, Transaction
)


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for Payments"""
    enrollment_details = serializers.SerializerMethodField()
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    is_successful = serializers.BooleanField(read_only=True)
    net_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'enrollment', 'enrollment_details', 'parent',
            'parent_name', 'amount', 'currency', 'payment_method',
            'status', 'gateway', 'gateway_transaction_id',
            'gateway_customer_id', 'gateway_payment_method_id',
            'invoice_number', 'description', 'metadata',
            'receipt_url', 'invoice_pdf_url', 'paid_at',
            'failed_at', 'failure_reason', 'refunded_at',
            'refund_reason', 'refund_amount', 'notes',
            'is_successful', 'net_amount', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'invoice_number', 'status', 'gateway_transaction_id',
            'gateway_customer_id', 'receipt_url', 'invoice_pdf_url',
            'paid_at', 'failed_at', 'refunded_at', 'created_at', 'updated_at'
        ]
    
    def get_enrollment_details(self, obj):
        return {
            'learner_name': obj.enrollment.learner.full_name,
            'tutor_name': obj.enrollment.tutor.user.full_name
        }


class PaymentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating payments"""
    
    class Meta:
        model = Payment
        fields = [
            'enrollment', 'amount', 'currency', 'payment_method',
            'gateway', 'description', 'metadata'
        ]
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        return value
    
    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['parent'] = request.user.parent_profile
        return super().create(validated_data)


class PaymentIntentSerializer(serializers.Serializer):
    """Serializer for creating payment intent (Stripe)"""
    enrollment_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    payment_method_id = serializers.CharField(required=False)
    save_payment_method = serializers.BooleanField(default=False)


class SubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for Subscriptions"""
    enrollment_details = serializers.SerializerMethodField()
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    total_payments_made = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Subscription
        fields = [
            'id', 'enrollment', 'enrollment_details', 'parent',
            'parent_name', 'billing_cycle', 'amount', 'currency',
            'status', 'gateway', 'gateway_subscription_id',
            'gateway_customer_id', 'start_date', 'next_billing_date',
            'end_date', 'trial_end_date', 'cancelled_at',
            'cancellation_reason', 'pause_collection', 'paused_at',
            'auto_renew', 'failed_payment_count', 'is_active',
            'total_payments_made', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'status', 'gateway_subscription_id', 'gateway_customer_id',
            'cancelled_at', 'paused_at', 'failed_payment_count',
            'created_at', 'updated_at'
        ]
    
    def get_enrollment_details(self, obj):
        return {
            'learner_name': obj.enrollment.learner.full_name,
            'tutor_name': obj.enrollment.tutor.user.full_name
        }


class SubscriptionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating subscriptions"""
    
    class Meta:
        model = Subscription
        fields = [
            'enrollment', 'billing_cycle', 'amount', 'currency',
            'gateway', 'start_date', 'trial_end_date', 'auto_renew'
        ]
    
    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['parent'] = request.user.parent_profile
        
        # Calculate next billing date based on billing cycle
        from datetime import timedelta
        start_date = validated_data['start_date']
        billing_cycle = validated_data['billing_cycle']
        
        if billing_cycle == 'weekly':
            validated_data['next_billing_date'] = start_date + timedelta(weeks=1)
        elif billing_cycle == 'monthly':
            validated_data['next_billing_date'] = start_date + timedelta(days=30)
        elif billing_cycle == 'quarterly':
            validated_data['next_billing_date'] = start_date + timedelta(days=90)
        elif billing_cycle == 'yearly':
            validated_data['next_billing_date'] = start_date + timedelta(days=365)
        
        return super().create(validated_data)


class SubscriptionCancelSerializer(serializers.Serializer):
    """Serializer for canceling subscriptions"""
    cancellation_reason = serializers.CharField()
    cancel_immediately = serializers.BooleanField(default=False)


class InvoiceSerializer(serializers.ModelSerializer):
    """Serializer for Invoices"""
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    enrollment_details = serializers.SerializerMethodField()
    is_overdue = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Invoice
        fields = [
            'id', 'parent', 'parent_name', 'enrollment',
            'enrollment_details', 'payment', 'invoice_number',
            'issue_date', 'due_date', 'subtotal', 'tax_amount',
            'discount_amount', 'total_amount', 'currency',
            'status', 'line_items', 'notes', 'terms',
            'pdf_url', 'sent_at', 'paid_at', 'is_overdue',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'invoice_number', 'sent_at', 'paid_at',
            'created_at', 'updated_at'
        ]
    
    def get_enrollment_details(self, obj):
        return {
            'learner_name': obj.enrollment.learner.full_name,
            'tutor_name': obj.enrollment.tutor.user.full_name
        }
    
    def validate(self, attrs):
        # Calculate total amount
        subtotal = attrs.get('subtotal', Decimal('0.00'))
        tax_amount = attrs.get('tax_amount', Decimal('0.00'))
        discount_amount = attrs.get('discount_amount', Decimal('0.00'))
        
        calculated_total = subtotal + tax_amount - discount_amount
        
        if 'total_amount' in attrs and attrs['total_amount'] != calculated_total:
            raise serializers.ValidationError({
                'total_amount': 'Total amount does not match calculated value'
            })
        
        attrs['total_amount'] = calculated_total
        return attrs


class InvoiceCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating invoices"""
    
    class Meta:
        model = Invoice
        fields = [
            'parent', 'enrollment', 'issue_date', 'due_date',
            'subtotal', 'tax_amount', 'discount_amount',
            'currency', 'line_items', 'notes', 'terms'
        ]


class PaymentMethodSerializer(serializers.ModelSerializer):
    """Serializer for Payment Methods"""
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    
    class Meta:
        model = PaymentMethod
        fields = [
            'id', 'parent', 'parent_name', 'gateway',
            'gateway_payment_method_id', 'type', 'last4',
            'brand', 'exp_month', 'exp_year', 'is_default',
            'is_active', 'billing_details', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'gateway_payment_method_id', 'last4', 'brand',
            'created_at', 'updated_at'
        ]


class PaymentMethodCreateSerializer(serializers.Serializer):
    """Serializer for adding payment methods"""
    gateway = serializers.ChoiceField(choices=['stripe', 'paypal'])
    payment_method_token = serializers.CharField()
    is_default = serializers.BooleanField(default=False)
    billing_details = serializers.JSONField(required=False)


class RefundSerializer(serializers.ModelSerializer):
    """Serializer for Refunds"""
    payment_invoice_number = serializers.CharField(source='payment.invoice_number', read_only=True)
    requested_by_name = serializers.CharField(source='requested_by.full_name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.full_name', read_only=True)
    
    class Meta:
        model = Refund
        fields = [
            'id', 'payment', 'payment_invoice_number', 'amount',
            'reason', 'status', 'gateway_refund_id',
            'requested_by', 'requested_by_name', 'approved_by',
            'approved_by_name', 'processed_at', 'failed_reason',
            'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'status', 'gateway_refund_id', 'requested_by',
            'approved_by', 'processed_at', 'created_at', 'updated_at'
        ]


class RefundRequestSerializer(serializers.ModelSerializer):
    """Serializer for requesting refunds"""
    
    class Meta:
        model = Refund
        fields = ['payment', 'amount', 'reason']
    
    def validate_amount(self, value):
        payment = self.initial_data.get('payment')
        if payment:
            from .models import Payment
            payment_obj = Payment.objects.get(id=payment)
            if value > payment_obj.amount:
                raise serializers.ValidationError("Refund amount cannot exceed payment amount")
        return value
    
    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['requested_by'] = request.user
        return super().create(validated_data)


class RefundApprovalSerializer(serializers.Serializer):
    """Serializer for approving/rejecting refunds"""
    approved = serializers.BooleanField()
    notes = serializers.CharField(required=False, allow_blank=True)


class TransactionSerializer(serializers.ModelSerializer):
    """Serializer for Transactions"""
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    
    class Meta:
        model = Transaction
        fields = [
            'id', 'parent', 'parent_name', 'enrollment', 'payment',
            'transaction_type', 'amount', 'currency', 'description',
            'balance_before', 'balance_after', 'metadata', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class PaymentStatsSerializer(serializers.Serializer):
    """Serializer for payment statistics"""
    total_revenue = serializers.DecimalField(max_digits=10, decimal_places=2)
    total_payments = serializers.IntegerField()
    successful_payments = serializers.IntegerField()
    failed_payments = serializers.IntegerField()
    total_refunds = serializers.DecimalField(max_digits=10, decimal_places=2)
    pending_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    active_subscriptions = serializers.IntegerField()


class PaymentHistorySerializer(serializers.ModelSerializer):
    """Lightweight serializer for payment history"""
    enrollment_learner = serializers.CharField(source='enrollment.learner.full_name', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'enrollment_learner', 'amount', 'currency',
            'status', 'payment_method', 'invoice_number',
            'paid_at', 'created_at'
        ]