# backend/sessions/serializers.py

from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
from .models import Session, SessionFeedback, Attendance, Assignment


class SessionSerializer(serializers.ModelSerializer):
    """Serializer for Sessions"""
    learner_name = serializers.CharField(source='enrollment.learner.full_name', read_only=True)
    tutor_name = serializers.CharField(source='enrollment.tutor.user.full_name', read_only=True)
    is_upcoming = serializers.BooleanField(read_only=True)
    is_past = serializers.BooleanField(read_only=True)
    actual_duration_minutes = serializers.FloatField(read_only=True)
    
    class Meta:
        model = Session
        fields = [
            'id', 'enrollment', 'learner_name', 'tutor_name',
            'title', 'description', 'scheduled_start', 'scheduled_end',
            'actual_start', 'actual_end', 'duration', 'status',
            'google_meet_link', 'google_calendar_event_id',
            'location', 'session_type', 'materials_needed',
            'homework_assigned', 'topics_covered', 'recording_url',
            'recording_consent_given', 'tutor_attended',
            'learner_attended', 'cancellation_reason', 'cancelled_by',
            'cancelled_at', 'rescheduled_from', 'reminder_sent',
            'reminder_sent_at', 'notes', 'is_upcoming', 'is_past',
            'actual_duration_minutes', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'status', 'google_calendar_event_id', 'actual_start',
            'actual_end', 'cancelled_at', 'reminder_sent', 'reminder_sent_at',
            'created_at', 'updated_at'
        ]
    
    def validate(self, attrs):
        if attrs.get('scheduled_start') and attrs.get('scheduled_end'):
            if attrs['scheduled_end'] <= attrs['scheduled_start']:
                raise serializers.ValidationError({
                    'scheduled_end': 'End time must be after start time'
                })
        return attrs


class SessionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating sessions"""
    
    class Meta:
        model = Session
        fields = [
            'enrollment', 'title', 'description', 'scheduled_start',
            'scheduled_end', 'duration', 'session_type', 'location',
            'materials_needed', 'recording_consent_given'
        ]
    
    def validate_enrollment(self, value):
        if value.status != 'active':
            raise serializers.ValidationError("Enrollment must be active to schedule sessions")
        return value
    
    def validate_scheduled_start(self, value):
        if value < timezone.now():
            raise serializers.ValidationError("Cannot schedule sessions in the past")
        return value


class SessionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating sessions"""
    
    class Meta:
        model = Session
        fields = [
            'title', 'description', 'scheduled_start', 'scheduled_end',
            'duration', 'location', 'materials_needed', 'homework_assigned',
            'topics_covered', 'notes'
        ]


class SessionCancelSerializer(serializers.Serializer):
    """Serializer for canceling sessions"""
    cancellation_reason = serializers.CharField()
    cancelled_by = serializers.ChoiceField(choices=Session.CANCELLATION_BY_CHOICES)


class SessionRescheduleSerializer(serializers.Serializer):
    """Serializer for rescheduling sessions"""
    new_start = serializers.DateTimeField()
    new_end = serializers.DateTimeField()
    reason = serializers.CharField(required=False)
    
    def validate(self, attrs):
        if attrs['new_end'] <= attrs['new_start']:
            raise serializers.ValidationError("End time must be after start time")
        if attrs['new_start'] < timezone.now():
            raise serializers.ValidationError("Cannot reschedule to past time")
        return attrs


class SessionCheckInSerializer(serializers.Serializer):
    """Serializer for session check-in"""
    user_type = serializers.ChoiceField(choices=['tutor', 'learner'])


class SessionFeedbackSerializer(serializers.ModelSerializer):
    """Serializer for Session Feedback"""
    session_title = serializers.CharField(source='session.title', read_only=True)
    provided_by_name = serializers.CharField(source='provided_by.full_name', read_only=True)
    
    class Meta:
        model = SessionFeedback
        fields = [
            'id', 'session', 'session_title', 'provided_by',
            'provided_by_name', 'learner_engagement',
            'learner_understanding', 'session_quality',
            'technical_issues', 'technical_issues_description',
            'feedback_text', 'suggestions', 'would_recommend',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'provided_by', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['provided_by'] = request.user
        return super().create(validated_data)


class AttendanceSerializer(serializers.ModelSerializer):
    """Serializer for Attendance"""
    session_title = serializers.CharField(source='session.title', read_only=True)
    
    class Meta:
        model = Attendance
        fields = [
            'id', 'session', 'session_title', 'tutor_checked_in',
            'tutor_check_in_time', 'learner_checked_in',
            'learner_check_in_time', 'tutor_checked_out',
            'tutor_check_out_time', 'learner_checked_out',
            'learner_check_out_time', 'late_arrival',
            'late_arrival_minutes', 'early_departure',
            'early_departure_minutes', 'notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AssignmentSerializer(serializers.ModelSerializer):
    """Serializer for Assignments"""
    learner_name = serializers.CharField(source='enrollment.learner.full_name', read_only=True)
    tutor_name = serializers.CharField(source='enrollment.tutor.user.full_name', read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)
    grade_percentage = serializers.FloatField(read_only=True)
    
    class Meta:
        model = Assignment
        fields = [
            'id', 'enrollment', 'learner_name', 'tutor_name',
            'session', 'title', 'description', 'instructions',
            'due_date', 'assigned_date', 'points_possible',
            'points_earned', 'grade', 'status', 'submission_text',
            'submission_files', 'submitted_at', 'graded_at',
            'feedback', 'google_classroom_assignment_id',
            'allow_late_submission', 'is_extra_credit',
            'is_overdue', 'grade_percentage',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'assigned_date', 'submitted_at', 'graded_at',
            'status', 'created_at', 'updated_at'
        ]
    
    def validate_due_date(self, value):
        if value < timezone.now():
            raise serializers.ValidationError("Due date cannot be in the past")
        return value
    
    def validate_points_possible(self, value):
        if value < 0:
            raise serializers.ValidationError("Points possible cannot be negative")
        return value


class AssignmentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating assignments"""
    
    class Meta:
        model = Assignment
        fields = [
            'enrollment', 'session', 'title', 'description',
            'instructions', 'due_date', 'points_possible',
            'allow_late_submission', 'is_extra_credit'
        ]


class AssignmentSubmitSerializer(serializers.Serializer):
    """Serializer for submitting assignments"""
    submission_text = serializers.CharField(required=False, allow_blank=True)
    submission_files = serializers.ListField(
        child=serializers.URLField(),
        required=False,
        allow_empty=True
    )
    
    def validate(self, attrs):
        if not attrs.get('submission_text') and not attrs.get('submission_files'):
            raise serializers.ValidationError(
                "Either submission_text or submission_files is required"
            )
        return attrs


class AssignmentGradeSerializer(serializers.Serializer):
    """Serializer for grading assignments"""
    points_earned = serializers.IntegerField(min_value=0)
    grade = serializers.CharField(max_length=10, required=False)
    feedback = serializers.CharField(required=False, allow_blank=True)
    
    def validate_points_earned(self, value):
        assignment = self.context.get('assignment')
        if assignment and value > assignment.points_possible:
            raise serializers.ValidationError(
                f"Points earned cannot exceed points possible ({assignment.points_possible})"
            )
        return value


class SessionListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for session listings"""
    learner_name = serializers.CharField(source='enrollment.learner.full_name', read_only=True)
    tutor_name = serializers.CharField(source='enrollment.tutor.user.full_name', read_only=True)
    
    class Meta:
        model = Session
        fields = [
            'id', 'enrollment', 'learner_name', 'tutor_name',
            'title', 'scheduled_start', 'scheduled_end',
            'duration', 'status', 'session_type',
            'google_meet_link', 'is_upcoming'
        ]


class SessionDetailSerializer(serializers.ModelSerializer):
    """Detailed session serializer with related data"""
    learner_name = serializers.CharField(source='enrollment.learner.full_name', read_only=True)
    tutor_name = serializers.CharField(source='enrollment.tutor.user.full_name', read_only=True)
    attendance = AttendanceSerializer(read_only=True)
    feedback = SessionFeedbackSerializer(many=True, read_only=True)
    assignments = AssignmentSerializer(many=True, read_only=True)
    
    class Meta:
        model = Session
        fields = [
            'id', 'enrollment', 'learner_name', 'tutor_name',
            'title', 'description', 'scheduled_start', 'scheduled_end',
            'actual_start', 'actual_end', 'duration', 'status',
            'google_meet_link', 'location', 'session_type',
            'materials_needed', 'homework_assigned', 'topics_covered',
            'recording_url', 'recording_consent_given',
            'tutor_attended', 'learner_attended',
            'attendance', 'feedback', 'assignments',
            'notes', 'created_at', 'updated_at'
        ]


class SessionCalendarSerializer(serializers.ModelSerializer):
    """Serializer for calendar view"""
    learner_name = serializers.CharField(source='enrollment.learner.full_name', read_only=True)
    tutor_name = serializers.CharField(source='enrollment.tutor.user.full_name', read_only=True)
    
    class Meta:
        model = Session
        fields = [
            'id', 'title', 'scheduled_start', 'scheduled_end',
            'learner_name', 'tutor_name', 'status',
            'session_type', 'google_meet_link'
        ]


class SessionStatsSerializer(serializers.Serializer):
    """Serializer for session statistics"""
    total_sessions = serializers.IntegerField()
    completed_sessions = serializers.IntegerField()
    upcoming_sessions = serializers.IntegerField()
    cancelled_sessions = serializers.IntegerField()
    total_hours = serializers.FloatField()
    attendance_rate = serializers.FloatField()
    average_session_rating = serializers.FloatField()