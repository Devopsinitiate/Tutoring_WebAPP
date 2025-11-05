# backend/users/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RegistrationView, LoginView, LogoutView,
    UserProfileView, PasswordChangeView,
    PasswordResetRequestView, PasswordResetConfirmView,
    EmailVerificationView, ParentViewSet, LearnerViewSet,
    TutorViewSet, TutorReviewViewSet
)

router = DefaultRouter()
router.register(r'parents', ParentViewSet, basename='parent')
router.register(r'learners', LearnerViewSet, basename='learner')
router.register(r'tutors', TutorViewSet, basename='tutor')
router.register(r'reviews', TutorReviewViewSet, basename='review')

urlpatterns = [
    # Authentication
    path('register/', RegistrationView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    
    # Profile
    path('profile/', UserProfileView.as_view(), name='profile'),
    
    # Password Management
    path('password/change/', PasswordChangeView.as_view(), name='password-change'),
    path('password/reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path('password/reset/confirm/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
    
    # Email Verification
    path('verify-email/', EmailVerificationView.as_view(), name='verify-email'),
    
    # Router URLs
    path('', include(router.urls)),
]