# backend/enrollments/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    EnrollmentRequestViewSet, EnrollmentViewSet,
    ProgressUpdateViewSet, LearnerNoteViewSet
)

router = DefaultRouter()
router.register(r'requests', EnrollmentRequestViewSet, basename='enrollment-request')
router.register(r'enrollments', EnrollmentViewSet, basename='enrollment')
router.register(r'progress', ProgressUpdateViewSet, basename='progress-update')
router.register(r'notes', LearnerNoteViewSet, basename='learner-note')

urlpatterns = [
    path('', include(router.urls)),
]