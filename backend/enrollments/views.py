# backend/enrollments/views.py

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Count, Q

from .models import EnrollmentRequest, Enrollment, ProgressUpdate, LearnerNote
from .serializers import (
    EnrollmentRequestSerializer, EnrollmentRequestCreateSerializer,
    EnrollmentRequestAssignSerializer, EnrollmentRequestReviewSerializer,
    EnrollmentSerializer, EnrollmentCreateSerializer,
    EnrollmentUpdateStatusSerializer, ProgressUpdateSerializer,
    ProgressUpdateCreateSerializer, LearnerNoteSerializer,
    EnrollmentDetailSerializer, EnrollmentStatsSerializer
)
from users.permissions import IsParent, IsTutor, IsAdmin, IsTutorOfEnrollment


class EnrollmentRequestViewSet(viewsets.ModelViewSet):
    """ViewSet for Enrollment Requests"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return EnrollmentRequestCreateSerializer
        elif self.action == 'assign_tutor':
            return EnrollmentRequestAssignSerializer
        elif self.action == 'review':
            return EnrollmentRequestReviewSerializer
        return EnrollmentRequestSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return EnrollmentRequest.objects.all()
        elif user.role == 'parent':
            return EnrollmentRequest.objects.filter(parent__user=user)
        elif user.role == 'tutor':
            return EnrollmentRequest.objects.filter(assigned_tutor__user=user)
        
        return EnrollmentRequest.objects.none()
    
    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsParent()]
        elif self.action == 'assign_tutor':
            return [IsAuthenticated(), IsAdmin()]
        return [IsAuthenticated()]
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsAdmin])
    def assign_tutor(self, request, pk=None):
        """Assign a tutor to enrollment request (admin only)"""
        enrollment_request = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        from users.models import Tutor
        tutor = Tutor.objects.get(user_id=serializer.validated_data['tutor_id'])
        
        enrollment_request.assigned_tutor = tutor
        enrollment_request.assigned_by = request.user
        enrollment_request.assigned_at = timezone.now()
        enrollment_request.status = 'tutor_assigned'
        enrollment_request.save()
        
        # TODO: Send notification to parent
        
        return Response({
            'message': 'Tutor assigned successfully',
            'data': EnrollmentRequestSerializer(enrollment_request).data
        })
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsParent])
    def review(self, request, pk=None):
        """Parent reviews and approves/rejects assigned tutor"""
        enrollment_request = self.get_object()
        
        if enrollment_request.status != 'tutor_assigned':
            return Response(
                {'error': 'Enrollment request is not in tutor_assigned status'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        if serializer.validated_data['approved']:
            enrollment_request.status = 'approved'
            enrollment_request.parent_response = serializer.validated_data.get('response', '')
        else:
            enrollment_request.status = 'rejected'
            enrollment_request.rejection_reason = serializer.validated_data['rejection_reason']
        
        enrollment_request.reviewed_at = timezone.now()
        enrollment_request.save()
        
        # TODO: Send notification to admin and tutor
        
        return Response({
            'message': f"Tutor {'approved' if serializer.validated_data['approved'] else 'rejected'} successfully",
            'data': EnrollmentRequestSerializer(enrollment_request).data
        })
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending enrollment requests (admin view)"""
        if request.user.role != 'admin':
            return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
        
        queryset = self.get_queryset().filter(status='pending')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def my_requests(self, request):
        """Get current user's enrollment requests"""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class EnrollmentViewSet(viewsets.ModelViewSet):
    """ViewSet for Enrollments"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return EnrollmentCreateSerializer
        elif self.action == 'update_status':
            return EnrollmentUpdateStatusSerializer
        elif self.action == 'retrieve':
            return EnrollmentDetailSerializer
        return EnrollmentSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return Enrollment.objects.all()
        elif user.role == 'parent':
            return Enrollment.objects.filter(parent__user=user)
        elif user.role == 'tutor':
            return Enrollment.objects.filter(tutor__user=user)
        
        return Enrollment.objects.none()
    
    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [IsAuthenticated(), IsAdmin()]
        elif self.action == 'update_status':
            return [IsAuthenticated(), IsAdmin()]
        return [IsAuthenticated()]
    
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update enrollment status"""
        enrollment = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        old_status = enrollment.status
        enrollment.status = serializer.validated_data['status']
        
        if serializer.validated_data.get('notes'):
            enrollment.notes = f"{enrollment.notes}\n{timezone.now()}: {serializer.validated_data['notes']}"
        
        enrollment.save()
        
        # TODO: Send notifications based on status change
        
        return Response({
            'message': f'Status updated from {old_status} to {enrollment.status}',
            'data': EnrollmentSerializer(enrollment).data
        })
    
    @action(detail=True, methods=['post'])
    def sign_contract(self, request, pk=None):
        """Mark contract as signed"""
        enrollment = self.get_object()
        
        if enrollment.contract_signed:
            return Response(
                {'error': 'Contract already signed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        enrollment.contract_signed = True
        enrollment.contract_signed_at = timezone.now()
        enrollment.save()
        
        return Response({'message': 'Contract signed successfully'})
    
    @action(detail=True, methods=['get'])
    def progress(self, request, pk=None):
        """Get all progress updates for an enrollment"""
        enrollment = self.get_object()
        updates = enrollment.progress_updates.all()
        serializer = ProgressUpdateSerializer(updates, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get active enrollments"""
        queryset = self.get_queryset().filter(status='active')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get enrollment statistics"""
        queryset = self.get_queryset()
        
        stats = {
            'total_enrollments': queryset.count(),
            'active_enrollments': queryset.filter(status='active').count(),
            'completed_enrollments': queryset.filter(status='completed').count(),
            'total_sessions': sum(e.total_sessions_completed for e in queryset),
            'total_hours': 0,  # Calculate from sessions
            'average_rating': 0,  # Calculate from reviews
        }
        
        serializer = EnrollmentStatsSerializer(stats)
        return Response(serializer.data)


class ProgressUpdateViewSet(viewsets.ModelViewSet):
    """ViewSet for Progress Updates"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ProgressUpdateCreateSerializer
        return ProgressUpdateSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return ProgressUpdate.objects.all()
        elif user.role == 'parent':
            return ProgressUpdate.objects.filter(enrollment__parent__user=user)
        elif user.role == 'tutor':
            return ProgressUpdate.objects.filter(enrollment__tutor__user=user)
        
        return ProgressUpdate.objects.none()
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update']:
            return [IsAuthenticated(), IsTutor() | IsAdmin()]
        return [IsAuthenticated()]
    
    def perform_create(self, serializer):
        progress_update = serializer.save(uploaded_by=self.request.user)
        
        # TODO: Send notification to parent
        
        return progress_update
    
    @action(detail=True, methods=['post'])
    def mark_viewed(self, request, pk=None):
        """Mark progress update as viewed by parent"""
        progress_update = self.get_object()
        
        if request.user.role != 'parent':
            return Response(
                {'error': 'Only parents can mark updates as viewed'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        progress_update.parent_viewed = True
        progress_update.parent_viewed_at = timezone.now()
        progress_update.save()
        
        return Response({'message': 'Marked as viewed'})
    
    @action(detail=False, methods=['get'])
    def unread(self, request):
        """Get unread progress updates (for parents)"""
        if request.user.role != 'parent':
            return Response(
                {'error': 'Only parents can view unread updates'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        queryset = self.get_queryset().filter(parent_viewed=False)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class LearnerNoteViewSet(viewsets.ModelViewSet):
    """ViewSet for Learner Notes"""
    serializer_class = LearnerNoteSerializer
    permission_classes = [IsAuthenticated, IsTutor | IsAdmin]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'admin':
            return LearnerNote.objects.all()
        elif user.role == 'tutor':
            # Tutors can only see their own notes or non-private notes
            return LearnerNote.objects.filter(
                Q(created_by=user) | Q(is_private=False),
                learner__enrollments__tutor__user=user
            ).distinct()
        
        return LearnerNote.objects.none()
    
    @action(detail=False, methods=['get'])
    def by_learner(self, request):
        """Get notes for a specific learner"""
        learner_id = request.query_params.get('learner_id')
        
        if not learner_id:
            return Response(
                {'error': 'learner_id parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.get_queryset().filter(learner_id=learner_id)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)