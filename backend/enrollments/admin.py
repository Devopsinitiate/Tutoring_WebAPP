
# backend/enrollments/admin.py

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import EnrollmentRequest, Enrollment, ProgressUpdate, LearnerNote


@admin.register(EnrollmentRequest)
class EnrollmentRequestAdmin(admin.ModelAdmin):
    list_display = ['learner', 'parent', 'status', 'assigned_tutor', 'created_at']
    list_filter = ['status', 'created_at', 'assigned_at']
    search_fields = ['learner__first_name', 'learner__last_name', 'parent__user__email']
    raw_id_fields = ['parent', 'learner', 'assigned_tutor', 'assigned_by']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        (None, {'fields': ('id', 'parent', 'learner')}),
        (_('Request Details'), {'fields': ('subjects', 'preferred_schedule', 'learning_objectives', 'budget_range', 'additional_notes')}),
        (_('Status'), {'fields': ('status', 'assigned_tutor', 'assigned_by', 'assigned_at')}),
        (_('Review'), {'fields': ('reviewed_at', 'parent_response', 'rejection_reason')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['learner', 'tutor', 'status', 'start_date', 'package_type', 'hourly_rate', 'is_active']
    list_filter = ['status', 'package_type', 'start_date', 'contract_signed', 'auto_renew']
    search_fields = ['learner__first_name', 'learner__last_name', 'tutor__user__email']
    raw_id_fields = ['enrollment_request', 'learner', 'tutor', 'parent']
    readonly_fields = ['id', 'total_sessions_completed', 'completion_percentage', 'created_at', 'updated_at']
    
    fieldsets = (
        (None, {'fields': ('id', 'enrollment_request', 'learner', 'tutor', 'parent')}),
        (_('Package Details'), {'fields': ('subjects', 'package_type', 'sessions_per_week', 'session_duration', 'total_hours', 'hourly_rate')}),
        (_('Status & Dates'), {'fields': ('status', 'start_date', 'end_date')}),
        (_('Google Integration'), {'fields': ('google_classroom_id', 'google_classroom_link')}),
        (_('Contract'), {'fields': ('contract_signed', 'contract_signed_at', 'auto_renew')}),
        (_('Statistics'), {'fields': ('total_sessions_completed', 'completion_percentage')}),
        (_('Notes'), {'fields': ('notes',)}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(ProgressUpdate)
class ProgressUpdateAdmin(admin.ModelAdmin):
    list_display = ['enrollment', 'title', 'uploaded_by', 'is_milestone', 'parent_viewed', 'created_at']
    list_filter = ['is_milestone', 'parent_viewed', 'parent_notified', 'created_at']
    search_fields = ['enrollment__learner__first_name', 'title', 'feedback']
    raw_id_fields = ['enrollment', 'session', 'uploaded_by']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(LearnerNote)
class LearnerNoteAdmin(admin.ModelAdmin):
    list_display = ['learner', 'created_by', 'is_private', 'created_at']
    list_filter = ['is_private', 'created_at']
    search_fields = ['learner__first_name', 'learner__last_name', 'note']
    raw_id_fields = ['learner', 'created_by']
    readonly_fields = ['id', 'created_at', 'updated_at']