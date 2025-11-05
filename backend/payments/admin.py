# backend/payments/admin.py

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Payment, Subscription, Invoice, PaymentMethod, Refund, Transaction


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'parent', 'amount', 'currency', 'status', 'payment_method', 'paid_at']
    list_filter = ['status', 'payment_method', 'gateway', 'created_at', 'paid_at']
    search_fields = ['invoice_number', 'gateway_transaction_id', 'parent__user__email']
    raw_id_fields = ['enrollment', 'parent']
    readonly_fields = ['id', 'is_successful', 'net_amount', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        (None, {'fields': ('id', 'enrollment', 'parent', 'invoice_number')}),
        (_('Amount'), {'fields': ('amount', 'currency', 'is_successful', 'net_amount')}),
        (_('Payment Info'), {'fields': ('payment_method', 'gateway', 'description')}),
        (_('Gateway Details'), {'fields': ('gateway_transaction_id', 'gateway_customer_id', 'gateway_payment_method_id')}),
        (_('Status'), {'fields': ('status', 'paid_at', 'failed_at', 'failure_reason')}),
        (_('Refund'), {'fields': ('refunded_at', 'refund_reason', 'refund_amount')}),
        (_('Documents'), {'fields': ('receipt_url', 'invoice_pdf_url')}),
        (_('Metadata'), {'fields': ('metadata', 'notes')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['enrollment', 'parent', 'billing_cycle', 'amount', 'status', 'next_billing_date']
    list_filter = ['status', 'billing_cycle', 'gateway', 'auto_renew', 'created_at']
    search_fields = ['enrollment__learner__first_name', 'parent__user__email', 'gateway_subscription_id']
    raw_id_fields = ['enrollment', 'parent']
    readonly_fields = ['id', 'is_active', 'total_payments_made', 'created_at', 'updated_at']
    date_hierarchy = 'start_date'
    
    fieldsets = (
        (None, {'fields': ('id', 'enrollment', 'parent')}),
        (_('Billing'), {'fields': ('billing_cycle', 'amount', 'currency')}),
        (_('Status'), {'fields': ('status', 'is_active', 'auto_renew', 'pause_collection')}),
        (_('Gateway'), {'fields': ('gateway', 'gateway_subscription_id', 'gateway_customer_id')}),
        (_('Dates'), {'fields': ('start_date', 'next_billing_date', 'end_date', 'trial_end_date')}),
        (_('Cancellation'), {'fields': ('cancelled_at', 'cancellation_reason', 'paused_at')}),
        (_('Statistics'), {'fields': ('total_payments_made', 'failed_payment_count')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'parent', 'total_amount', 'currency', 'status', 'issue_date', 'due_date']
    list_filter = ['status', 'issue_date', 'due_date', 'created_at']
    search_fields = ['invoice_number', 'parent__user__email']
    raw_id_fields = ['parent', 'enrollment', 'payment']
    readonly_fields = ['id', 'is_overdue', 'created_at', 'updated_at']
    date_hierarchy = 'issue_date'
    
    fieldsets = (
        (None, {'fields': ('id', 'invoice_number', 'parent', 'enrollment', 'payment')}),
        (_('Dates'), {'fields': ('issue_date', 'due_date', 'is_overdue')}),
        (_('Amounts'), {'fields': ('subtotal', 'tax_amount', 'discount_amount', 'total_amount', 'currency')}),
        (_('Status'), {'fields': ('status', 'sent_at', 'paid_at')}),
        (_('Details'), {'fields': ('line_items', 'notes', 'terms')}),
        (_('Documents'), {'fields': ('pdf_url',)}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ['parent', 'type', 'brand', 'last4', 'is_default', 'is_active', 'exp_month', 'exp_year']
    list_filter = ['type', 'brand', 'is_default', 'is_active', 'gateway']
    search_fields = ['parent__user__email', 'gateway_payment_method_id', 'last4']
    raw_id_fields = ['parent']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ['payment', 'amount', 'status', 'requested_by', 'approved_by', 'processed_at']
    list_filter = ['status', 'created_at', 'processed_at']
    search_fields = ['payment__invoice_number', 'gateway_refund_id', 'reason']
    raw_id_fields = ['payment', 'requested_by', 'approved_by']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_type', 'amount', 'currency', 'parent', 'enrollment', 'created_at']
    list_filter = ['transaction_type', 'currency', 'created_at']
    search_fields = ['parent__user__email', 'description']
    raw_id_fields = ['parent', 'enrollment', 'payment']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'