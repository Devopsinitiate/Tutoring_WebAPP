# backend/enrollments/serializers.py

from rest_framework import serializers
from django.utils import timezone
from .models import EnrollmentRequest, Enrollment, ProgressUpdate, LearnerNote
from users.serializers import LearnerSerializer, TutorListSerializer, UserSerializer


class EnrollmentRequestSerializer(serializers.ModelSerializer):
    """Serializer for Enrollment Requests"""
    learner_name = serializers.CharField(source='learner.full_name', read_only=True)
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    tutor_name = serializers.CharField(source='assigned_tutor.user.full_name', read_only=True)
    
    class Meta:
        model = EnrollmentRequest
        fields = [
            'id', 'parent', 'parent_name', 'learner', 'learner_name',
            'subjects', 'preferred_schedule', 'learning_objectives',
            'budget_range', 'additional_notes', 'status',
            'assigned_tutor', 'tutor_name', 'assigned_by',
            'assigned_at', 'reviewed_at', 'parent_response',
            'rejection_reason', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'status', 'assigned_tutor', 'assigned_by',
            'assigned_at', 'reviewed_at', 'created_at', 'updated_at'
        ]
    
    def validate_subjects(self, value):
        """Validate subjects JSON structure"""
        if not isinstance(value, list):
            raise serializers.ValidationError("subjects must be a list")
        if not value:
            raise serializers.ValidationError("At least one subject is required")
        return value


class EnrollmentRequestCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating enrollment requests"""
    
    class Meta:
        model = EnrollmentRequest
        fields = [
            'learner', 'subjects', 'preferred_schedule',
            'learning_objectives', 'budget_range', 'additional_notes'
        ]
    
    def create(self, validated_data):
        # Get parent from request context
        request = self.context.get('request')
        validated_data['parent'] = request.user.parent_profile
        return super().create(validated_data)


class EnrollmentRequestAssignSerializer(serializers.Serializer):
    """Serializer for assigning tutor to enrollment request"""
    tutor_id = serializers.UUIDField()
    notes = serializers.CharField(required=False, allow_blank=True)
    
    def validate_tutor_id(self, value):
        from users.models import Tutor
        try:
            tutor = Tutor.objects.get(user_id=value)
            if not tutor.is_verified:
                raise serializers.ValidationError("Tutor is not verified")
            if not tutor.is_available:
                raise serializers.ValidationError("Tutor is not available")
        except Tutor.DoesNotExist:
            raise serializers.ValidationError("Tutor not found")
        return value


class EnrollmentRequestReviewSerializer(serializers.Serializer):
    """Serializer for parent review of assigned tutor"""
    approved = serializers.BooleanField()
    response = serializers.CharField(required=False, allow_blank=True)
    rejection_reason = serializers.CharField(required=False, allow_blank=True)
    
    def validate(self, attrs):
        if not attrs['approved'] and not attrs.get('rejection_reason'):
            raise serializers.ValidationError({
                "rejection_reason": "Rejection reason is required when not approving"
            })
        return attrs


class EnrollmentSerializer(serializers.ModelSerializer):
    """Serializer for Enrollments"""
    learner_details = LearnerSerializer(source='learner', read_only=True)
    tutor_details = TutorListSerializer(source='tutor', read_only=True)
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    total_sessions_completed = serializers.IntegerField(read_only=True)
    completion_percentage = serializers.FloatField(read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Enrollment
        fields = [
            'id', 'enrollment_request', 'learner', 'learner_details',
            'tutor', 'tutor_details', 'parent', 'parent_name',
            'subjects', 'package_type', 'sessions_per_week',
            'session_duration', 'total_hours', 'hourly_rate',
            'status', 'start_date', 'end_date',
            'google_classroom_id', 'google_classroom_link',
            'contract_signed', 'contract_signed_at', 'auto_renew',
            'notes', 'total_sessions_completed', 'completion_percentage',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'status', 'google_classroom_id', 'google_classroom_link',
            'contract_signed_at', 'created_at', 'updated_at'
        ]


class EnrollmentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating enrollments (from approved request)"""
    
    class Meta:
        model = Enrollment
        fields = [
            'enrollment_request', 'package_type', 'sessions_per_week',
            'session_duration', 'total_hours', 'hourly_rate',
            'start_date', 'auto_renew', 'notes'
        ]
    
    def validate_enrollment_request(self, value):
        if value.status != 'approved':
            raise serializers.ValidationError("Enrollment request must be approved first")
        if hasattr(value, 'enrollment'):
            raise serializers.ValidationError("Enrollment already exists for this request")
        return value
    
    def create(self, validated_data):
        request_obj = validated_data['enrollment_request']
        
        # Auto-populate from request
        validated_data['learner'] = request_obj.learner
        validated_data['tutor'] = request_obj.assigned_tutor
        validated_data['parent'] = request_obj.parent
        validated_data['subjects'] = request_obj.subjects
        
        enrollment = super().create(validated_data)
        
        # Update request status
        request_obj.status = 'completed'
        request_obj.save()
        
        return enrollment


class EnrollmentUpdateStatusSerializer(serializers.Serializer):
    """Serializer for updating enrollment status"""
    status = serializers.ChoiceField(choices=Enrollment.STATUS_CHOICES)
    notes = serializers.CharField(required=False, allow_blank=True)


class ProgressUpdateSerializer(serializers.ModelSerializer):
    """Serializer for Progress Updates"""
    enrollment_details = serializers.SerializerMethodField()
    uploaded_by_name = serializers.CharField(source='uploaded_by.full_name', read_only=True)
    
    class Meta:
        model = ProgressUpdate
        fields = [
            'id', 'enrollment', 'enrollment_details', 'session',
            'uploaded_by', 'uploaded_by_name', 'title', 'feedback',
            'strengths', 'areas_for_improvement', 'homework_assigned',
            'homework_completed', 'attendance_rating',
            'participation_rating', 'understanding_rating',
            'attachments', 'is_milestone', 'parent_notified',
            'parent_viewed', 'parent_viewed_at', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'uploaded_by', 'parent_notified', 'parent_viewed',
            'parent_viewed_at', 'created_at', 'updated_at'
        ]
    
    def get_enrollment_details(self, obj):
        return {
            'learner_name': obj.enrollment.learner.full_name,
            'tutor_name': obj.enrollment.tutor.user.full_name
        }
    
    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['uploaded_by'] = request.user
        return super().create(validated_data)


class ProgressUpdateCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating progress updates"""
    
    class Meta:
        model = ProgressUpdate
        fields = [
            'enrollment', 'session', 'title', 'feedback',
            'strengths', 'areas_for_improvement', 'homework_assigned',
            'homework_completed', 'attendance_rating',
            'participation_rating', 'understanding_rating',
            'attachments', 'is_milestone'
        ]


class LearnerNoteSerializer(serializers.ModelSerializer):
    """Serializer for Learner Notes"""
    learner_name = serializers.CharField(source='learner.full_name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    
    class Meta:
        model = LearnerNote
        fields = [
            'id', 'learner', 'learner_name', 'created_by',
            'created_by_name', 'note', 'is_private',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['created_by'] = request.user
        return super().create(validated_data)


class EnrollmentStatsSerializer(serializers.Serializer):
    """Serializer for enrollment statistics"""
    total_enrollments = serializers.IntegerField()
    active_enrollments = serializers.IntegerField()
    completed_enrollments = serializers.IntegerField()
    total_sessions = serializers.IntegerField()
    total_hours = serializers.FloatField()
    average_rating = serializers.FloatField()


class EnrollmentDetailSerializer(serializers.ModelSerializer):
    """Detailed enrollment serializer with related data"""
    learner = LearnerSerializer(read_only=True)
    tutor = TutorListSerializer(read_only=True)
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    recent_progress = serializers.SerializerMethodField()
    upcoming_sessions = serializers.SerializerMethodField()
    
    class Meta:
        model = Enrollment
        fields = [
            'id', 'enrollment_request', 'learner', 'tutor',
            'parent_name', 'subjects', 'package_type',
            'sessions_per_week', 'session_duration', 'total_hours',
            'hourly_rate', 'status', 'start_date', 'end_date',
            'google_classroom_id', 'google_classroom_link',
            'contract_signed', 'auto_renew', 'notes',
            'total_sessions_completed', 'completion_percentage',
            'recent_progress', 'upcoming_sessions',
            'created_at', 'updated_at'
        ]
    
    def get_recent_progress(self, obj):
        from sessions.serializers import ProgressUpdateSerializer
        updates = obj.progress_updates.all()[:5]
        return ProgressUpdateSerializer(updates, many=True).data
    
    def get_upcoming_sessions(self, obj):
        from sessions.models import Session
        from sessions.serializers import SessionSerializer
        sessions = Session.objects.filter(
            enrollment=obj,
            scheduled_start__gte=timezone.now(),
            status='scheduled'
        ).order_by('scheduled_start')[:5]
        return SessionSerializer(sessions, many=True).data