# backend/users/serializers.py

from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import authenticate
from django.utils import timezone
from datetime import timedelta
from .models import (
    User, Parent, Learner, Tutor, TutorReview,
    EmailVerificationToken, PasswordResetToken
)
import secrets


class UserSerializer(serializers.ModelSerializer):
    """Basic user serializer"""
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'role',
            'phone', 'profile_picture', 'is_email_verified',
            'is_phone_verified', 'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'is_email_verified', 'is_phone_verified']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'email', 'password', 'password_confirm', 'first_name',
            'last_name', 'role', 'phone'
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password": "Passwords do not match."})
        
        # Validate role
        if attrs['role'] not in ['parent', 'tutor']:
            raise serializers.ValidationError({"role": "Invalid role. Must be 'parent' or 'tutor'."})
        
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        user = User.objects.create_user(
            password=password,
            **validated_data
        )
        
        # Create verification token
        token = secrets.token_urlsafe(32)
        EmailVerificationToken.objects.create(
            user=user,
            token=token,
            expires_at=timezone.now() + timedelta(hours=24)
        )
        
        # TODO: Send verification email
        
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')
        
        if email and password:
            user = authenticate(
                request=self.context.get('request'),
                username=email,
                password=password
            )
            
            if not user:
                raise serializers.ValidationError("Invalid email or password.")
            
            if not user.is_active:
                raise serializers.ValidationError("User account is disabled.")
        else:
            raise serializers.ValidationError("Must include email and password.")
        
        attrs['user'] = user
        return attrs


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for password change"""
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({"new_password": "Passwords do not match."})
        return attrs
    
    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect.")
        return value


class PasswordResetRequestSerializer(serializers.Serializer):
    """Serializer for password reset request"""
    email = serializers.EmailField()
    
    def validate_email(self, value):
        try:
            user = User.objects.get(email=value)
        except User.DoesNotExist:
            # Don't reveal if user exists
            pass
        return value


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Serializer for password reset confirmation"""
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({"new_password": "Passwords do not match."})
        return attrs


class ParentSerializer(serializers.ModelSerializer):
    """Serializer for Parent profile"""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Parent
        fields = [
            'user', 'address', 'city', 'state', 'country',
            'postal_code', 'emergency_contact_name',
            'emergency_contact_phone', 'preferred_communication', 'timezone'
        ]


class ParentCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating Parent profile"""
    
    class Meta:
        model = Parent
        fields = [
            'address', 'city', 'state', 'country', 'postal_code',
            'emergency_contact_name', 'emergency_contact_phone',
            'preferred_communication', 'timezone'
        ]


class LearnerSerializer(serializers.ModelSerializer):
    """Serializer for Learner"""
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    age = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Learner
        fields = [
            'id', 'parent', 'parent_name', 'first_name', 'last_name',
            'date_of_birth', 'age', 'grade_level', 'subjects_needed',
            'learning_goals', 'special_needs', 'profile_picture',
            'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def validate_subjects_needed(self, value):
        """Validate subjects_needed JSON structure"""
        if not isinstance(value, list):
            raise serializers.ValidationError("subjects_needed must be a list")
        
        for subject in value:
            if not isinstance(subject, dict):
                raise serializers.ValidationError("Each subject must be a dictionary")
            if 'subject' not in subject or 'level' not in subject:
                raise serializers.ValidationError("Each subject must have 'subject' and 'level' keys")
        
        return value


class LearnerCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating Learner (auto-assigns parent from request)"""
    
    class Meta:
        model = Learner
        fields = [
            'first_name', 'last_name', 'date_of_birth', 'grade_level',
            'subjects_needed', 'learning_goals', 'special_needs', 'profile_picture'
        ]
    
    def create(self, validated_data):
        # Get parent from request context
        request = self.context.get('request')
        parent = request.user.parent_profile
        validated_data['parent'] = parent
        return super().create(validated_data)


class TutorSerializer(serializers.ModelSerializer):
    """Serializer for Tutor profile"""
    user = UserSerializer(read_only=True)
    average_rating = serializers.DecimalField(source='rating', max_digits=3, decimal_places=2, read_only=True)
    
    class Meta:
        model = Tutor
        fields = [
            'user', 'bio', 'education_level', 'subjects', 'hourly_rate',
            'availability', 'years_of_experience', 'certifications',
            'languages', 'resume', 'video_introduction',
            'background_check_status', 'average_rating', 'total_reviews',
            'total_sessions', 'is_available', 'is_verified', 'timezone',
            'created_at'
        ]
        read_only_fields = [
            'background_check_status', 'average_rating', 'total_reviews',
            'total_sessions', 'is_verified', 'created_at'
        ]
    
    def validate_subjects(self, value):
        """Validate subjects JSON structure"""
        if not isinstance(value, list):
            raise serializers.ValidationError("subjects must be a list")
        
        for subject in value:
            if not isinstance(subject, dict):
                raise serializers.ValidationError("Each subject must be a dictionary")
            if 'subject' not in subject or 'expertise' not in subject:
                raise serializers.ValidationError("Each subject must have 'subject' and 'expertise' keys")
        
        return value
    
    def validate_hourly_rate(self, value):
        if value < 5:
            raise serializers.ValidationError("Hourly rate must be at least $5.00")
        return value


class TutorCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating Tutor profile"""
    
    class Meta:
        model = Tutor
        fields = [
            'bio', 'education_level', 'subjects', 'hourly_rate',
            'availability', 'years_of_experience', 'certifications',
            'languages', 'resume', 'video_introduction', 'timezone', 'is_available'
        ]


class TutorListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for tutor listings"""
    name = serializers.CharField(source='user.full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    profile_picture = serializers.ImageField(source='user.profile_picture', read_only=True)
    
    class Meta:
        model = Tutor
        fields = [
            'user', 'name', 'email', 'profile_picture', 'bio',
            'subjects', 'hourly_rate', 'rating', 'total_reviews',
            'years_of_experience', 'is_available', 'is_verified'
        ]


class TutorReviewSerializer(serializers.ModelSerializer):
    """Serializer for Tutor reviews"""
    parent_name = serializers.CharField(source='parent.user.full_name', read_only=True)
    tutor_name = serializers.CharField(source='tutor.user.full_name', read_only=True)
    
    class Meta:
        model = TutorReview
        fields = [
            'id', 'tutor', 'tutor_name', 'parent', 'parent_name',
            'rating', 'review_text', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_rating(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value
    
    def create(self, validated_data):
        # Get parent from request context
        request = self.context.get('request')
        if request.user.role == 'parent':
            validated_data['parent'] = request.user.parent_profile
        return super().create(validated_data)


class EmailVerificationSerializer(serializers.Serializer):
    """Serializer for email verification"""
    token = serializers.CharField()
    
    def validate_token(self, value):
        try:
            token_obj = EmailVerificationToken.objects.get(token=value)
            if not token_obj.is_valid():
                raise serializers.ValidationError("Token is invalid or expired")
        except EmailVerificationToken.DoesNotExist:
            raise serializers.ValidationError("Invalid token")
        return value


class UserProfileSerializer(serializers.ModelSerializer):
    """Complete user profile with role-specific data"""
    parent_profile = ParentSerializer(read_only=True)
    tutor_profile = TutorSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'role',
            'phone', 'profile_picture', 'is_email_verified',
            'is_phone_verified', 'is_active', 'created_at',
            'parent_profile', 'tutor_profile'
        ]
        read_only_fields = ['id', 'created_at', 'role']