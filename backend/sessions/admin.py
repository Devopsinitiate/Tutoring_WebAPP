
# backend/sessions/admin.py

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Session, SessionFeedback, Attendance, Assignment


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ['title', 'enrollment', 'scheduled_start', 'duration', 'status', 'session_type']
    list_filter = ['status', 'session_type', 'scheduled_start', 'tutor_attended', 'learner_attended']
    search_fields = ['title', 'enrollment__learner__first_name', 'enrollment__tutor__user__email']
    raw_id_fields = ['enrollment', 'rescheduled_from']
    readonly_fields = ['id', 'is_upcoming', 'is_past', 'actual_duration_minutes', 'created_at', 'updated_at']
    date_hierarchy = 'scheduled_start'
    
    fieldsets = (
        (None, {'fields': ('id', 'enrollment', 'title', 'description')}),
        (_('Schedule'), {'fields': ('scheduled_start', 'scheduled_end', 'actual_start', 'actual_end', 'duration')}),
        (_('Meeting Info'), {'fields': ('session_type', 'google_meet_link', 'google_calendar_event_id', 'location')}),
        (_('Status'), {'fields': ('status', 'tutor_attended', 'learner_attended')}),
        (_('Content'), {'fields': ('materials_needed', 'homework_assigned', 'topics_covered')}),
        (_('Recording'), {'fields': ('recording_url', 'recording_consent_given')}),
        (_('Cancellation'), {'fields': ('cancellation_reason', 'cancelled_by', 'cancelled_at', 'rescheduled_from')}),
        (_('Reminders'), {'fields': ('reminder_sent', 'reminder_sent_at')}),
        (_('Notes'), {'fields': ('notes',)}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(SessionFeedback)
class SessionFeedbackAdmin(admin.ModelAdmin):
    list_display = ['session', 'provided_by', 'session_quality', 'learner_engagement', 'would_recommend', 'created_at']
    list_filter = ['session_quality', 'learner_engagement', 'technical_issues', 'would_recommend', 'created_at']
    search_fields = ['session__title', 'provided_by__email', 'feedback_text']
    raw_id_fields = ['session', 'provided_by']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['session', 'tutor_checked_in', 'learner_checked_in', 'late_arrival', 'early_departure']
    list_filter = ['tutor_checked_in', 'learner_checked_in', 'late_arrival', 'early_departure']
    search_fields = ['session__title']
    raw_id_fields = ['session']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ['title', 'enrollment', 'due_date', 'status', 'points_earned', 'points_possible', 'grade']
    list_filter = ['status', 'due_date', 'is_extra_credit', 'allow_late_submission']
    search_fields = ['title', 'enrollment__learner__first_name', 'description']
    raw_id_fields = ['enrollment', 'session']
    readonly_fields = ['id', 'is_overdue', 'grade_percentage', 'assigned_date', 'created_at', 'updated_at']
    date_hierarchy = 'due_date'
    
    fieldsets = (
        (None, {'fields': ('id', 'enrollment', 'session', 'title', 'description', 'instructions')}),
        (_('Dates'), {'fields': ('assigned_date', 'due_date', 'allow_late_submission')}),
        (_('Grading'), {'fields': ('points_possible', 'points_earned', 'grade', 'grade_percentage', 'is_extra_credit')}),
        (_('Status'), {'fields': ('status', 'is_overdue')}),
        (_('Submission'), {'fields': ('submission_text', 'submission_files', 'submitted_at')}),
        (_('Feedback'), {'fields': ('feedback', 'graded_at')}),
        (_('Google Classroom'), {'fields': ('google_classroom_assignment_id',)}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )