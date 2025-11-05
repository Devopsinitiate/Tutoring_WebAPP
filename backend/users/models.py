# backend/users/models.py

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, EmailValidator
from django.utils.translation import gettext_lazy as _
import uuid


class UserManager(BaseUserManager):
    """Custom user manager for email-based authentication"""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('Email address is required'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', 'admin')
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True'))
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User model with role-based access"""
    
    ROLE_CHOICES = [
        ('parent', 'Parent'),
        ('tutor', 'Tutor'),
        ('learner', 'Learner'),
        ('admin', 'Admin'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=150, unique=True, blank=True, null=True)
    email = models.EmailField(
        _('email address'),
        unique=True,
        validators=[EmailValidator()],
        help_text=_('Required. Valid email address.')
    )
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        help_text=_('User role in the system')
    )
    phone = models.CharField(max_length=20, blank=True, null=True)
    profile_picture = models.ImageField(
        upload_to='profile_pictures/',
        blank=True,
        null=True
    )
    is_email_verified = models.BooleanField(default=False)
    is_phone_verified = models.BooleanField(default=False)
    google_credentials = models.JSONField(
        default=dict,
        blank=True,
        help_text=_('Stored Google OAuth credentials')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login_ip = models.GenericIPAddressField(blank=True, null=True)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['role']
    
    class Meta:
        db_table = 'users'
        verbose_name = _('User')
        verbose_name_plural = _('Users')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.email} ({self.get_role_display()})"
    
    def save(self, *args, **kwargs):
        # Auto-generate username from email if not provided
        if not self.username:
            self.username = self.email.split('@')[0]
        super().save(*args, **kwargs)
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email


class Parent(models.Model):
    """Extended profile for Parent users"""
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='parent_profile'
    )
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    postal_code = models.CharField(max_length=20, blank=True, null=True)
    emergency_contact_name = models.CharField(max_length=100, blank=True, null=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True, null=True)
    preferred_communication = models.CharField(
        max_length=20,
        choices=[
            ('email', 'Email'),
            ('phone', 'Phone'),
            ('sms', 'SMS'),
        ],
        default='email'
    )
    timezone = models.CharField(max_length=50, default='UTC')
    
    class Meta:
        db_table = 'parents'
        verbose_name = _('Parent')
        verbose_name_plural = _('Parents')
    
    def __str__(self):
        return f"Parent: {self.user.full_name}"


class Learner(models.Model):
    """Model for students/children"""
    
    GRADE_LEVELS = [
        ('preschool', 'Preschool'),
        ('kindergarten', 'Kindergarten'),
        ('grade_1', 'Grade 1'),
        ('grade_2', 'Grade 2'),
        ('grade_3', 'Grade 3'),
        ('grade_4', 'Grade 4'),
        ('grade_5', 'Grade 5'),
        ('grade_6', 'Grade 6'),
        ('grade_7', 'Grade 7'),
        ('grade_8', 'Grade 8'),
        ('grade_9', 'Grade 9'),
        ('grade_10', 'Grade 10'),
        ('grade_11', 'Grade 11'),
        ('grade_12', 'Grade 12'),
        ('college', 'College'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parent = models.ForeignKey(
        Parent,
        on_delete=models.CASCADE,
        related_name='learners'
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    grade_level = models.CharField(max_length=20, choices=GRADE_LEVELS)
    subjects_needed = models.JSONField(
        default=list,
        help_text=_('List of subjects: [{"subject": "Math", "level": "Intermediate"}]')
    )
    learning_goals = models.TextField(blank=True, null=True)
    special_needs = models.TextField(
        blank=True,
        null=True,
        help_text=_('Any special learning needs or accommodations')
    )
    profile_picture = models.ImageField(
        upload_to='learner_pictures/',
        blank=True,
        null=True
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'learners'
        verbose_name = _('Learner')
        verbose_name_plural = _('Learners')
        ordering = ['first_name', 'last_name']
        indexes = [
            models.Index(fields=['parent', 'is_active']),
            models.Index(fields=['grade_level']),
        ]
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self):
        from datetime import date
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )


class Tutor(models.Model):
    """Extended profile for Tutor users"""
    
    EDUCATION_LEVELS = [
        ('high_school', 'High School'),
        ('associate', 'Associate Degree'),
        ('bachelor', 'Bachelor\'s Degree'),
        ('master', 'Master\'s Degree'),
        ('doctorate', 'Doctorate'),
    ]
    
    VERIFICATION_STATUSES = [
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='tutor_profile'
    )
    bio = models.TextField(
        help_text=_('Brief description of teaching experience and approach')
    )
    education_level = models.CharField(
        max_length=20,
        choices=EDUCATION_LEVELS,
        blank=True,
        null=True
    )
    subjects = models.JSONField(
        default=list,
        help_text=_('List of subjects: [{"subject": "Math", "expertise": "Expert"}]')
    )
    hourly_rate = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(5.00)]
    )
    availability = models.JSONField(
        default=dict,
        help_text=_('Weekly availability schedule')
    )
    years_of_experience = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(50)],
        default=0
    )
    certifications = models.JSONField(
        default=list,
        blank=True,
        help_text=_('List of certifications')
    )
    languages = models.JSONField(
        default=list,
        help_text=_('Languages spoken: ["English", "Spanish"]')
    )
    resume = models.FileField(
        upload_to='tutor_resumes/',
        blank=True,
        null=True
    )
    video_introduction = models.URLField(blank=True, null=True)
    background_check_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_STATUSES,
        default='pending'
    )
    background_check_date = models.DateField(blank=True, null=True)
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0.00), MaxValueValidator(5.00)]
    )
    total_reviews = models.IntegerField(default=0)
    total_sessions = models.IntegerField(default=0)
    is_available = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    timezone = models.CharField(max_length=50, default='UTC')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tutors'
        verbose_name = _('Tutor')
        verbose_name_plural = _('Tutors')
        ordering = ['-rating', '-total_reviews']
        indexes = [
            models.Index(fields=['is_verified', 'is_available']),
            models.Index(fields=['rating']),
            models.Index(fields=['hourly_rate']),
        ]
    
    def __str__(self):
        return f"Tutor: {self.user.full_name}"
    
    def update_rating(self):
        """Recalculate average rating from reviews"""
        from django.db.models import Avg
        reviews = self.reviews.filter(is_active=True)
        if reviews.exists():
            avg_rating = reviews.aggregate(Avg('rating'))['rating__avg']
            self.rating = round(avg_rating, 2)
            self.total_reviews = reviews.count()
            self.save(update_fields=['rating', 'total_reviews'])


class TutorReview(models.Model):
    """Reviews and ratings for tutors"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tutor = models.ForeignKey(
        Tutor,
        on_delete=models.CASCADE,
        related_name='reviews'
    )
    parent = models.ForeignKey(
        Parent,
        on_delete=models.CASCADE,
        related_name='reviews_given'
    )
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text=_('Rating from 1 to 5 stars')
    )
    review_text = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tutor_reviews'
        verbose_name = _('Tutor Review')
        verbose_name_plural = _('Tutor Reviews')
        ordering = ['-created_at']
        unique_together = ['tutor', 'parent']
        indexes = [
            models.Index(fields=['tutor', 'is_active']),
            models.Index(fields=['rating']),
        ]
    
    def __str__(self):
        return f"Review for {self.tutor.user.full_name} by {self.parent.user.full_name}"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update tutor rating after saving review
        self.tutor.update_rating()


class EmailVerificationToken(models.Model):
    """Email verification tokens"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_tokens')
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'email_verification_tokens'
        verbose_name = _('Email Verification Token')
        verbose_name_plural = _('Email Verification Tokens')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Token for {self.user.email}"
    
    def is_valid(self):
        from django.utils import timezone
        return not self.is_used and timezone.now() < self.expires_at


class PasswordResetToken(models.Model):
    """Password reset tokens"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reset_tokens')
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'password_reset_tokens'
        verbose_name = _('Password Reset Token')
        verbose_name_plural = _('Password Reset Tokens')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Reset token for {self.user.email}"
    
    def is_valid(self):
        from django.utils import timezone
        return not self.is_used and timezone.now() < self.expires_at