# backend/sessions/views.py

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Q, Avg, Count
from datetime import timedelta

from .models import Session, SessionFeedback, Attendance, Assignment
from .serializers import (
    SessionSerializer, SessionCreateSerializer, SessionUpdateSerializer,
    SessionCancelSerializer, SessionRescheduleSerializer,
    SessionCheckInSerializer, SessionFeedbackSerializer,
    AttendanceSerializer, AssignmentSerializer,
    AssignmentCreateSerializer, AssignmentSubmitSerializer,
    AssignmentGradeSerializer, SessionListSerializer,
    SessionDetailSerializer, SessionCalendarSerializer,
    SessionStatsSerializer
)
from users.permissions import IsTutor, IsParent, IsAdmin, IsTutorOfEnrollment


class SessionViewSet(viewsets.ModelViewSet):
    """ViewSet for Sessions"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SessionCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return SessionUpdateSerializer
        elif self.action == 'list':
            return SessionListSerializer
        elif self.action == 'retrieve':
            return SessionDetailSerializer
        elif self.action == 'calendar':
            return SessionCalendarSerializer
        elif self.action == 'cancel':
            return SessionCancelSerializer
        elif self.action == 'reschedule':
            return SessionRescheduleSerializer
        elif self.action == 'check_in':
            return SessionCheckInSerializer
        return SessionSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return Session.objects.all()
        elif user.role == 'parent':
            return Session.objects.filter(enrollment__parent__user=user)
        elif user.role == 'tutor':
            return Session.objects.filter(enrollment__tutor__user=user)
        
        return Session.objects.none()
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsTutor() | IsAdmin()]
        return [IsAuthenticated()]
    
    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming sessions"""
        queryset = self.get_queryset().filter(
            scheduled_start__gte=timezone.now(),
            status__in=['scheduled', 'confirmed']
        ).order_by('scheduled_start')
        
        serializer = SessionListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def past(self, request):
        """Get past sessions"""
        queryset = self.get_queryset().filter(
            scheduled_end__lt=timezone.now()
        ).order_by('-scheduled_start')
        
        serializer = SessionListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def today(self, request):
        """Get today's sessions"""
        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        
        queryset = self.get_queryset().filter(
            scheduled_start__gte=today_start,
            scheduled_start__lt=today_end
        ).order_by('scheduled_start')
        
        serializer = SessionListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def calendar(self, request):
        """Get sessions for calendar view"""
        start_date = request.query_params.get('start')
        end_date = request.query_params.get('end')
        
        queryset = self.get_queryset()
        
        if start_date:
            queryset = queryset.filter(scheduled_start__gte=start_date)
        if end_date:
            queryset = queryset.filter(scheduled_end__lte=end_date)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a session"""
        session = self.get_object()
        
        if session.status in ['completed', 'cancelled']:
            return Response(
                {'error': 'Cannot cancel a completed or already cancelled session'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session.status = 'cancelled'
        session.cancellation_reason = serializer.validated_data['cancellation_reason']
        session.cancelled_by = serializer.validated_data['cancelled_by']
        session.cancelled_at = timezone.now()
        session.save()
        
        # TODO: Send notifications
        
        return Response({'message': 'Session cancelled successfully'})
    
    @action(detail=True, methods=['post'])
    def reschedule(self, request, pk=None):
        """Reschedule a session"""
        old_session = self.get_object()
        
        if old_session.status in ['completed', 'cancelled']:
            return Response(
                {'error': 'Cannot reschedule a completed or cancelled session'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Create new session
        new_session = Session.objects.create(
            enrollment=old_session.enrollment,
            title=old_session.title,
            description=old_session.description,
            scheduled_start=serializer.validated_data['new_start'],
            scheduled_end=serializer.validated_data['new_end'],
            duration=old_session.duration,
            session_type=old_session.session_type,
            location=old_session.location,
            rescheduled_from=old_session
        )
        
        # Mark old session as rescheduled
        old_session.status = 'rescheduled'
        old_session.save()
        
        # TODO: Send notifications
        
        return Response({
            'message': 'Session rescheduled successfully',
            'new_session': SessionSerializer(new_session).data
        })
    
    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        """Start a session"""
        session = self.get_object()
        
        if session.status != 'scheduled' and session.status != 'confirmed':
            return Response(
                {'error': 'Session is not in a startable state'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.status = 'in_progress'
        session.actual_start = timezone.now()
        session.save()
        
        return Response({'message': 'Session started'})
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Complete a session"""
        session = self.get_object()
        
        if session.status != 'in_progress':
            return Response(
                {'error': 'Session must be in progress to complete'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.status = 'completed'
        session.actual_end = timezone.now()
        session.save()
        
        # Update tutor's total sessions
        session.enrollment.tutor.total_sessions += 1
        session.enrollment.tutor.save()
        
        return Response({'message': 'Session completed'})
    
    @action(detail=True, methods=['post'])
    def check_in(self, request, pk=None):
        """Check in to a session"""
        session = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user_type = serializer.validated_data['user_type']
        
        # Get or create attendance record
        attendance, created = Attendance.objects.get_or_create(session=session)
        
        now = timezone.now()
        
        if user_type == 'tutor':
            if request.user.role != 'tutor':
                return Response({'error': 'Only tutors can check in as tutor'}, status=status.HTTP_403_FORBIDDEN)
            
            attendance.tutor_checked_in = True
            attendance.tutor_check_in_time = now
            session.tutor_attended = True
        else:  # learner
            attendance.learner_checked_in = True
            attendance.learner_check_in_time = now
            session.learner_attended = True
        
        # Check if late
        if now > session.scheduled_start:
            attendance.late_arrival = True
            delta = now - session.scheduled_start
            attendance.late_arrival_minutes = int(delta.total_seconds() / 60)
        
        attendance.save()
        session.save()
        
        return Response({'message': f'{user_type.capitalize()} checked in successfully'})
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get session statistics"""
        queryset = self.get_queryset()
        
        total = queryset.count()
        completed = queryset.filter(status='completed').count()
        upcoming = queryset.filter(
            scheduled_start__gte=timezone.now(),
            status='scheduled'
        ).count()
        cancelled = queryset.filter(status='cancelled').count()
        
        # Calculate total hours from completed sessions
        completed_sessions = queryset.filter(status='completed')
        total_hours = sum(s.duration for s in completed_sessions) / 60.0
        
        # Calculate attendance rate
        attended = queryset.filter(
            status='completed',
            tutor_attended=True,
            learner_attended=True
        ).count()
        attendance_rate = (attended / completed * 100) if completed > 0 else 0
        
        stats = {
            'total_sessions': total,
            'completed_sessions': completed,
            'upcoming_sessions': upcoming,
            'cancelled_sessions': cancelled,
            'total_hours': total_hours,
            'attendance_rate': round(attendance_rate, 2),
            'average_session_rating': 0  # TODO: Calculate from feedback
        }
        
        serializer = SessionStatsSerializer(stats)
        return Response(serializer.data)


class SessionFeedbackViewSet(viewsets.ModelViewSet):
    """ViewSet for Session Feedback"""
    serializer_class = SessionFeedbackSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return SessionFeedback.objects.all()
        elif user.role == 'parent':
            return SessionFeedback.objects.filter(
                Q(session__enrollment__parent__user=user) | Q(provided_by=user)
            )
        elif user.role == 'tutor':
            return SessionFeedback.objects.filter(
                Q(session__enrollment__tutor__user=user) | Q(provided_by=user)
            )
        
        return SessionFeedback.objects.none()


class AttendanceViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for Attendance (read-only, managed through sessions)"""
    serializer_class = AttendanceSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return Attendance.objects.all()
        elif user.role == 'parent':
            return Attendance.objects.filter(session__enrollment__parent__user=user)
        elif user.role == 'tutor':
            return Attendance.objects.filter(session__enrollment__tutor__user=user)
        
        return Attendance.objects.none()


class AssignmentViewSet(viewsets.ModelViewSet):
    """ViewSet for Assignments"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return AssignmentCreateSerializer
        elif self.action == 'submit':
            return AssignmentSubmitSerializer
        elif self.action == 'grade':
            return AssignmentGradeSerializer
        return AssignmentSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return Assignment.objects.all()
        elif user.role == 'parent':
            return Assignment.objects.filter(enrollment__parent__user=user)
        elif user.role == 'tutor':
            return Assignment.objects.filter(enrollment__tutor__user=user)
        elif user.role == 'learner':
            # Learners see their own assignments
            return Assignment.objects.filter(enrollment__learner__user=user)
        
        return Assignment.objects.none()
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'grade']:
            return [IsAuthenticated(), IsTutor() | IsAdmin()]
        elif self.action == 'submit':
            return [IsAuthenticated(), IsParent() | IsAdmin()]
        return [IsAuthenticated()]
    
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """Submit an assignment"""
        assignment = self.get_object()
        
        if assignment.status in ['graded', 'returned']:
            return Response(
                {'error': 'Assignment already graded'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        assignment.submission_text = serializer.validated_data.get('submission_text', '')
        assignment.submission_files = serializer.validated_data.get('submission_files', [])
        assignment.submitted_at = timezone.now()
        assignment.status = 'late' if assignment.is_overdue else 'submitted'
        assignment.save()
        
        # TODO: Send notification to tutor
        
        return Response({'message': 'Assignment submitted successfully'})
    
    @action(detail=True, methods=['post'])
    def grade(self, request, pk=None):
        """Grade an assignment"""
        assignment = self.get_object()
        
        if assignment.status not in ['submitted', 'late']:
            return Response(
                {'error': 'Assignment must be submitted before grading'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(data=request.data, context={'assignment': assignment})
        serializer.is_valid(raise_exception=True)
        
        assignment.points_earned = serializer.validated_data['points_earned']
        assignment.grade = serializer.validated_data.get('grade', '')
        assignment.feedback = serializer.validated_data.get('feedback', '')
        assignment.graded_at = timezone.now()
        assignment.status = 'graded'
        assignment.save()
        
        # TODO: Send notification to parent
        
        return Response({'message': 'Assignment graded successfully'})
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending assignments"""
        queryset = self.get_queryset().filter(status='assigned')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def overdue(self, request):
        """Get overdue assignments"""
        queryset = self.get_queryset().filter(
            due_date__lt=timezone.now(),
            status='assigned'
        )
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)