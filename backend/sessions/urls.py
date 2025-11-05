# backend/sessions/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SessionViewSet, SessionFeedbackViewSet,
    AttendanceViewSet, AssignmentViewSet
)

# Create router and register viewsets
router = DefaultRouter()
router.register(r'sessions', SessionViewSet, basename='session')
router.register(r'feedback', SessionFeedbackViewSet, basename='session-feedback')
router.register(r'attendance', AttendanceViewSet, basename='attendance')
router.register(r'assignments', AssignmentViewSet, basename='assignment')

# URL patterns
urlpatterns = [
    # Include all router URLs
    path('', include(router.urls)),
]