# backend/enrollments/models.py

from django.db import models
from django.core.validators import MinValueValidator
from django.utils.translation import gettext_lazy as _
from users.models import Parent, Learner, Tutor
import uuid


class EnrollmentRequest(models.Model):
    """Initial request from parent for tutoring services"""
    
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('reviewing', 'Under Review'),
        ('tutor_assigned', 'Tutor Assigned'),
        ('approved', 'Approved by Parent'),
        ('rejected', 'Rejected by Parent'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parent = models.ForeignKey(
        Parent,
        on_delete=models.CASCADE,
        related_name='enrollment_requests'
    )
    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name='enrollment_requests'
    )
    subjects = models.JSONField(
        help_text=_('Requested subjects with details')
    )
    preferred_schedule = models.JSONField(
        default=dict,
        help_text=_('Preferred days and times for sessions')
    )
    learning_objectives = models.TextField(
        help_text=_('What the parent wants the learner to achieve')
    )
    budget_range = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text=_('Expected budget per hour or per month')
    )
    additional_notes = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    assigned_tutor = models.ForeignKey(
        Tutor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_requests'
    )
    assigned_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enrollment_assignments'
    )
    assigned_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    parent_response = models.TextField(blank=True, null=True)
    rejection_reason = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'enrollment_requests'
        verbose_name = _('Enrollment Request')
        verbose_name_plural = _('Enrollment Requests')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['parent', 'status']),
            models.Index(fields=['assigned_tutor']),
        ]
    
    def __str__(self):
        return f"Request for {self.learner.full_name} - {self.status}"


class Enrollment(models.Model):
    """Active enrollment linking learner, tutor, and parent"""
    
    STATUS_CHOICES = [
        ('pending_payment', 'Pending Payment'),
        ('active', 'Active'),
        ('on_hold', 'On Hold'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('suspended', 'Suspended'),
    ]
    
    PACKAGE_TYPES = [
        ('hourly', 'Hourly'),
        ('weekly', 'Weekly Package'),
        ('monthly', 'Monthly Package'),
        ('custom', 'Custom Package'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment_request = models.OneToOneField(
        EnrollmentRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enrollment'
    )
    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    tutor = models.ForeignKey(
        Tutor,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    parent = models.ForeignKey(
        Parent,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    subjects = models.JSONField(
        help_text=_('Enrolled subjects with details')
    )
    package_type = models.CharField(
        max_length=20,
        choices=PACKAGE_TYPES,
        default='hourly'
    )
    sessions_per_week = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )
    session_duration = models.IntegerField(
        default=60,
        help_text=_('Duration in minutes'),
        validators=[MinValueValidator(15)]
    )
    total_hours = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_('Total hours for package deals')
    )
    hourly_rate = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(5.00)]
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending_payment'
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    google_classroom_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text=_('Google Classroom course ID')
    )
    google_classroom_link = models.URLField(blank=True, null=True)
    contract_signed = models.BooleanField(default=False)
    contract_signed_at = models.DateTimeField(null=True, blank=True)
    auto_renew = models.BooleanField(default=False)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'enrollments'
        verbose_name = _('Enrollment')
        verbose_name_plural = _('Enrollments')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'start_date']),
            models.Index(fields=['learner', 'status']),
            models.Index(fields=['tutor', 'status']),
            models.Index(fields=['parent']),
        ]
    
    def __str__(self):
        return f"{self.learner.full_name} with {self.tutor.user.full_name}"
    
    @property
    def is_active(self):
        return self.status == 'active'
    
    @property
    def total_sessions_completed(self):
        return self.sessions.filter(status='completed').count()
    
    @property
    def completion_percentage(self):
        if self.total_hours:
            completed_hours = sum(
                session.duration / 60 
                for session in self.sessions.filter(status='completed')
            )
            return (completed_hours / float(self.total_hours)) * 100
        return 0


class ProgressUpdate(models.Model):
    """Progress reports and feedback for enrolled learners"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='progress_updates'
    )
    session = models.ForeignKey(
        'sessions.Session',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='progress_updates'
    )
    uploaded_by = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='progress_updates_created'
    )
    title = models.CharField(max_length=200)
    feedback = models.TextField(
        help_text=_('Detailed feedback on learner progress')
    )
    strengths = models.TextField(blank=True, null=True)
    areas_for_improvement = models.TextField(blank=True, null=True)
    homework_assigned = models.TextField(blank=True, null=True)
    homework_completed = models.BooleanField(default=False)
    attendance_rating = models.IntegerField(
        choices=[
            (1, 'Poor'),
            (2, 'Fair'),
            (3, 'Good'),
            (4, 'Very Good'),
            (5, 'Excellent'),
        ],
        null=True,
        blank=True
    )
    participation_rating = models.IntegerField(
        choices=[
            (1, 'Poor'),
            (2, 'Fair'),
            (3, 'Good'),
            (4, 'Very Good'),
            (5, 'Excellent'),
        ],
        null=True,
        blank=True
    )
    understanding_rating = models.IntegerField(
        choices=[
            (1, 'Poor'),
            (2, 'Fair'),
            (3, 'Good'),
            (4, 'Very Good'),
            (5, 'Excellent'),
        ],
        null=True,
        blank=True
    )
    attachments = models.JSONField(
        default=list,
        blank=True,
        help_text=_('List of file URLs or paths')
    )
    is_milestone = models.BooleanField(
        default=False,
        help_text=_('Mark as significant milestone achievement')
    )
    parent_notified = models.BooleanField(default=False)
    parent_viewed = models.BooleanField(default=False)
    parent_viewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'progress_updates'
        verbose_name = _('Progress Update')
        verbose_name_plural = _('Progress Updates')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['enrollment', 'created_at']),
            models.Index(fields=['uploaded_by']),
            models.Index(fields=['is_milestone']),
        ]
    
    def __str__(self):
        return f"Progress for {self.enrollment.learner.full_name} - {self.title}"


class LearnerNote(models.Model):
    """Private notes about learners (for tutors and admins)"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name='notes'
    )
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='learner_notes_created'
    )
    note = models.TextField()
    is_private = models.BooleanField(
        default=True,
        help_text=_('If true, only visible to admins and note creator')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'learner_notes'
        verbose_name = _('Learner Note')
        verbose_name_plural = _('Learner Notes')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['learner', 'created_at']),
        ]
    
    def __str__(self):
        return f"Note for {self.learner.full_name} by {self.created_by.full_name}"