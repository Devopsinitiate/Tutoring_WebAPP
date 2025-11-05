# backend/sessions/models.py

from django.db import models
from django.core.validators import MinValueValidator
from django.utils.translation import gettext_lazy as _
from enrollments.models import Enrollment
import uuid


class Session(models.Model):
    """Individual tutoring sessions"""
    
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('confirmed', 'Confirmed'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rescheduled', 'Rescheduled'),
        ('no_show', 'No Show'),
    ]
    
    CANCELLATION_BY_CHOICES = [
        ('tutor', 'Tutor'),
        ('parent', 'Parent'),
        ('learner', 'Learner'),
        ('admin', 'Admin'),
        ('system', 'System'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='sessions'
    )
    title = models.CharField(
        max_length=200,
        help_text=_('Session topic or title')
    )
    description = models.TextField(blank=True, null=True)
    scheduled_start = models.DateTimeField(
        help_text=_('Scheduled start time')
    )
    scheduled_end = models.DateTimeField(
        help_text=_('Scheduled end time')
    )
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)
    duration = models.IntegerField(
        help_text=_('Duration in minutes'),
        validators=[MinValueValidator(15)]
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='scheduled'
    )
    google_meet_link = models.URLField(
        blank=True,
        null=True,
        help_text=_('Google Meet video conference link')
    )
    google_calendar_event_id = models.CharField(
        max_length=200,
        blank=True,
        null=True
    )
    location = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text=_('Physical location if in-person')
    )
    session_type = models.CharField(
        max_length=20,
        choices=[
            ('online', 'Online'),
            ('in_person', 'In Person'),
            ('hybrid', 'Hybrid'),
        ],
        default='online'
    )
    materials_needed = models.TextField(blank=True, null=True)
    homework_assigned = models.TextField(blank=True, null=True)
    topics_covered = models.JSONField(
        default=list,
        help_text=_('List of topics covered in session')
    )
    recording_url = models.URLField(
        blank=True,
        null=True,
        help_text=_('Link to session recording if available')
    )
    recording_consent_given = models.BooleanField(default=False)
    tutor_attended = models.BooleanField(default=False)
    learner_attended = models.BooleanField(default=False)
    cancellation_reason = models.TextField(blank=True, null=True)
    cancelled_by = models.CharField(
        max_length=20,
        choices=CANCELLATION_BY_CHOICES,
        blank=True,
        null=True
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    rescheduled_from = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rescheduled_sessions'
    )
    reminder_sent = models.BooleanField(default=False)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sessions'
        verbose_name = _('Session')
        verbose_name_plural = _('Sessions')
        ordering = ['-scheduled_start']
        indexes = [
            models.Index(fields=['enrollment', 'status']),
            models.Index(fields=['scheduled_start']),
            models.Index(fields=['status', 'scheduled_start']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.scheduled_start.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def is_upcoming(self):
        from django.utils import timezone
        return self.scheduled_start > timezone.now() and self.status == 'scheduled'
    
    @property
    def is_past(self):
        from django.utils import timezone
        return self.scheduled_end < timezone.now()
    
    @property
    def actual_duration_minutes(self):
        if self.actual_start and self.actual_end:
            delta = self.actual_end - self.actual_start
            return delta.total_seconds() / 60
        return None


class SessionFeedback(models.Model):
    """Feedback from tutor and parent about sessions"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        Session,
        on_delete=models.CASCADE,
        related_name='feedback'
    )
    provided_by = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='session_feedback_given'
    )
    learner_engagement = models.IntegerField(
        choices=[
            (1, 'Very Low'),
            (2, 'Low'),
            (3, 'Moderate'),
            (4, 'High'),
            (5, 'Very High'),
        ],
        null=True,
        blank=True
    )
    learner_understanding = models.IntegerField(
        choices=[
            (1, 'Very Poor'),
            (2, 'Poor'),
            (3, 'Fair'),
            (4, 'Good'),
            (5, 'Excellent'),
        ],
        null=True,
        blank=True
    )
    session_quality = models.IntegerField(
        choices=[
            (1, 'Very Poor'),
            (2, 'Poor'),
            (3, 'Fair'),
            (4, 'Good'),
            (5, 'Excellent'),
        ],
        null=True,
        blank=True
    )
    technical_issues = models.BooleanField(default=False)
    technical_issues_description = models.TextField(blank=True, null=True)
    feedback_text = models.TextField()
    suggestions = models.TextField(blank=True, null=True)
    would_recommend = models.BooleanField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'session_feedback'
        verbose_name = _('Session Feedback')
        verbose_name_plural = _('Session Feedback')
        ordering = ['-created_at']
        unique_together = ['session', 'provided_by']
        indexes = [
            models.Index(fields=['session']),
            models.Index(fields=['provided_by']),
        ]
    
    def __str__(self):
        return f"Feedback for {self.session.title} by {self.provided_by.full_name}"


class Attendance(models.Model):
    """Detailed attendance tracking"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.OneToOneField(
        Session,
        on_delete=models.CASCADE,
        related_name='attendance'
    )
    tutor_checked_in = models.BooleanField(default=False)
    tutor_check_in_time = models.DateTimeField(null=True, blank=True)
    learner_checked_in = models.BooleanField(default=False)
    learner_check_in_time = models.DateTimeField(null=True, blank=True)
    tutor_checked_out = models.BooleanField(default=False)
    tutor_check_out_time = models.DateTimeField(null=True, blank=True)
    learner_checked_out = models.BooleanField(default=False)
    learner_check_out_time = models.DateTimeField(null=True, blank=True)
    late_arrival = models.BooleanField(default=False)
    late_arrival_minutes = models.IntegerField(null=True, blank=True)
    early_departure = models.BooleanField(default=False)
    early_departure_minutes = models.IntegerField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'attendance'
        verbose_name = _('Attendance')
        verbose_name_plural = _('Attendance Records')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Attendance for {self.session.title}"


class Assignment(models.Model):
    """Homework and assignments for learners"""
    
    STATUS_CHOICES = [
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('submitted', 'Submitted'),
        ('graded', 'Graded'),
        ('returned', 'Returned'),
        ('late', 'Late Submission'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='assignments'
    )
    session = models.ForeignKey(
        Session,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assignments'
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    instructions = models.TextField(blank=True, null=True)
    due_date = models.DateTimeField()
    assigned_date = models.DateTimeField(auto_now_add=True)
    points_possible = models.IntegerField(
        validators=[MinValueValidator(0)],
        default=100
    )
    points_earned = models.IntegerField(
        validators=[MinValueValidator(0)],
        null=True,
        blank=True
    )
    grade = models.CharField(max_length=10, blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='assigned'
    )
    submission_text = models.TextField(blank=True, null=True)
    submission_files = models.JSONField(
        default=list,
        help_text=_('List of submitted file URLs')
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    graded_at = models.DateTimeField(null=True, blank=True)
    feedback = models.TextField(blank=True, null=True)
    google_classroom_assignment_id = models.CharField(
        max_length=200,
        blank=True,
        null=True
    )
    allow_late_submission = models.BooleanField(default=True)
    is_extra_credit = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'assignments'
        verbose_name = _('Assignment')
        verbose_name_plural = _('Assignments')
        ordering = ['-due_date']
        indexes = [
            models.Index(fields=['enrollment', 'status']),
            models.Index(fields=['due_date']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.title} - Due: {self.due_date.strftime('%Y-%m-%d')}"
    
    @property
    def is_overdue(self):
        # Robust check for overdue status.
        # Handle missing due_date (e.g., on admin add forms) and timezone-naive datetimes.
        from django.utils import timezone
        from datetime import datetime as _datetime, date as _date

        due = self.due_date
        if due is None:
            return False

        # If due is a date (not datetime), compare with local date
        if isinstance(due, _date) and not isinstance(due, _datetime):
            return self.status not in ['submitted', 'graded', 'returned'] and due < timezone.localdate()

        # Ensure due is timezone-aware datetime for comparison with timezone.now()
        if isinstance(due, _datetime):
            if timezone.is_naive(due):
                # assume current timezone
                due = timezone.make_aware(due, timezone.get_current_timezone())

        now = timezone.now()
        return now > due and self.status not in ['submitted', 'graded', 'returned']
    
    @property
    def grade_percentage(self):
        if self.points_earned is not None and self.points_possible > 0:
            return (self.points_earned / self.points_possible) * 100
        return None