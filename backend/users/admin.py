# backend/users/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, Parent, Learner, Tutor, TutorReview, EmailVerificationToken, PasswordResetToken


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['email', 'full_name', 'role', 'is_active', 'is_email_verified', 'created_at']
    list_filter = ['role', 'is_active', 'is_email_verified', 'is_staff', 'created_at']
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering = ['-created_at']
    readonly_fields = ['id', 'created_at', 'updated_at', 'last_login']
    
    fieldsets = (
        (None, {'fields': ('id', 'email', 'password')}),
        (_('Personal Info'), {'fields': ('first_name', 'last_name', 'phone', 'profile_picture')}),
        (_('Role & Permissions'), {'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('Verification'), {'fields': ('is_email_verified', 'is_phone_verified')}),
        (_('Important Dates'), {'fields': ('last_login', 'created_at', 'updated_at')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'role', 'password1', 'password2'),
        }),
    )


@admin.register(Parent)
class ParentAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'city', 'preferred_communication', 'timezone']
    list_filter = ['preferred_communication', 'country', 'state']
    search_fields = ['user__email', 'user__first_name', 'user__last_name', 'address', 'city']
    raw_id_fields = ['user']

    def phone(self, obj):
        """Return the related user's phone number for display in admin."""
        return getattr(obj.user, 'phone', None)
    phone.short_description = 'Phone'


@admin.register(Learner)
class LearnerAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'parent', 'age', 'grade_level', 'is_active', 'created_at']
    list_filter = ['grade_level', 'is_active', 'created_at']
    search_fields = ['first_name', 'last_name', 'parent__user__email']
    raw_id_fields = ['parent']
    readonly_fields = ['id', 'age', 'created_at', 'updated_at']
    
    fieldsets = (
        (None, {'fields': ('id', 'parent', 'first_name', 'last_name', 'date_of_birth', 'profile_picture')}),
        (_('Academic Info'), {'fields': ('grade_level', 'subjects_needed', 'learning_goals')}),
        (_('Special Requirements'), {'fields': ('special_needs',)}),
        (_('Status'), {'fields': ('is_active',)}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(Tutor)
class TutorAdmin(admin.ModelAdmin):
    list_display = ['user', 'hourly_rate', 'rating', 'total_reviews', 'is_verified', 'is_available', 'created_at']
    list_filter = ['is_verified', 'is_available', 'education_level', 'background_check_status', 'created_at']
    search_fields = ['user__email', 'user__first_name', 'user__last_name', 'bio']
    raw_id_fields = ['user']
    readonly_fields = ['rating', 'total_reviews', 'total_sessions', 'created_at', 'updated_at']
    
    fieldsets = (
        (None, {'fields': ('user', 'bio', 'education_level')}),
        (_('Teaching Info'), {'fields': ('subjects', 'hourly_rate', 'years_of_experience', 'certifications', 'languages')}),
        (_('Availability'), {'fields': ('availability', 'is_available', 'timezone')}),
        (_('Verification'), {'fields': ('is_verified', 'background_check_status', 'background_check_date')}),
        (_('Media'), {'fields': ('resume', 'video_introduction')}),
        (_('Statistics'), {'fields': ('rating', 'total_reviews', 'total_sessions')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(TutorReview)
class TutorReviewAdmin(admin.ModelAdmin):
    list_display = ['tutor', 'parent', 'rating', 'is_active', 'created_at']
    list_filter = ['rating', 'is_active', 'created_at']
    search_fields = ['tutor__user__email', 'parent__user__email', 'review_text']
    raw_id_fields = ['tutor', 'parent']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(EmailVerificationToken)
class EmailVerificationTokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'token', 'is_used', 'expires_at', 'created_at']
    list_filter = ['is_used', 'created_at']
    search_fields = ['user__email', 'token']
    raw_id_fields = ['user']
    readonly_fields = ['created_at']


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'token', 'is_used', 'expires_at', 'created_at']
    list_filter = ['is_used', 'created_at']
    search_fields = ['user__email', 'token']
    raw_id_fields = ['user']
    readonly_fields = ['created_at']