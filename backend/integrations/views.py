# backend/integrations/views.py

from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import redirect
from django.conf import settings
from django.http import JsonResponse
import logging

from .oauth import GoogleOAuthManager
from .google_classroom import GoogleClassroomManager, create_classroom_for_enrollment, sync_assignment_to_classroom
from .google_calendar import (
    GoogleCalendarManager, GoogleMeetManager,
    create_calendar_event_for_session, update_calendar_event_for_session,
    cancel_calendar_event_for_session, check_tutor_availability
)
from enrollments.models import Enrollment
from sessions.models import Session, Assignment
from users.permissions import IsAdmin, IsTutor

logger = logging.getLogger(__name__)


# OAuth Flow Views
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def google_oauth_authorize(request):
    """
    Start Google OAuth flow
    Returns authorization URL for user to grant access
    """
    try:
        auth_url, state = GoogleOAuthManager.get_authorization_url()
        
        # Store state in session for verification
        request.session['google_oauth_state'] = state
        
        return Response({
            'authorization_url': auth_url,
            'state': state
        })
        
    except Exception as e:
        logger.error(f"Error starting OAuth flow: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def google_oauth_callback(request):
    """
    Handle Google OAuth callback
    Exchange code for credentials and save to user
    """
    try:
        code = request.GET.get('code')
        state = request.GET.get('state')
        
        # Verify state
        stored_state = request.session.get('google_oauth_state')
        if state != stored_state:
            return Response(
                {'error': 'Invalid state parameter'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Exchange code for credentials
        credentials = GoogleOAuthManager.exchange_code_for_credentials(code)
        
        # Save credentials to user
        if request.user.is_authenticated:
            GoogleOAuthManager.save_credentials(request.user, credentials)
            
            return redirect(f"{settings.FRONTEND_URL}/settings/integrations?success=true")
        else:
            return Response(
                {'error': 'User not authenticated'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
    except Exception as e:
        logger.error(f"Error in OAuth callback: {e}")
        return redirect(f"{settings.FRONTEND_URL}/settings/integrations?error={str(e)}")


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def google_oauth_revoke(request):
    """Revoke Google OAuth access"""
    try:
        GoogleOAuthManager.revoke_credentials(request.user)
        
        return Response({
            'message': 'Google access revoked successfully'
        })
        
    except Exception as e:
        logger.error(f"Error revoking OAuth: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# Google Classroom Views
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdmin])
def create_classroom(request, enrollment_id):
    """
    Create Google Classroom for an enrollment
    Admin only
    """
    try:
        enrollment = Enrollment.objects.get(id=enrollment_id)
        
        if enrollment.google_classroom_id:
            return Response(
                {'error': 'Classroom already exists for this enrollment'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        course = create_classroom_for_enrollment(enrollment)
        
        return Response({
            'message': 'Classroom created successfully',
            'classroom': course
        })
        
    except Enrollment.DoesNotExist:
        return Response(
            {'error': 'Enrollment not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error creating classroom: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_classroom_details(request, enrollment_id):
    """Get Google Classroom details for an enrollment"""
    try:
        enrollment = Enrollment.objects.get(id=enrollment_id)
        
        # Check permissions
        if request.user.role not in ['admin', 'parent', 'tutor']:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if not enrollment.google_classroom_id:
            return Response(
                {'error': 'No classroom found for this enrollment'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        manager = GoogleClassroomManager()
        course = manager.get_course_details(enrollment.google_classroom_id)
        
        return Response({
            'classroom': {
                'id': course['id'],
                'name': course['name'],
                'link': course.get('alternateLink'),
                'enrollment_code': course.get('enrollmentCode'),
                'state': course['courseState']
            }
        })
        
    except Enrollment.DoesNotExist:
        return Response(
            {'error': 'Enrollment not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error getting classroom details: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsTutor | IsAdmin])
def sync_assignment(request, assignment_id):
    """Sync assignment to Google Classroom"""
    try:
        assignment = Assignment.objects.get(id=assignment_id)
        
        # Check permissions
        if request.user.role == 'tutor' and assignment.enrollment.tutor.user != request.user:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        coursework = sync_assignment_to_classroom(assignment)
        
        return Response({
            'message': 'Assignment synced successfully',
            'coursework': {
                'id': coursework['id'],
                'title': coursework['title'],
                'link': coursework.get('alternateLink')
            }
        })
        
    except Assignment.DoesNotExist:
        return Response(
            {'error': 'Assignment not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error syncing assignment: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsTutor | IsAdmin])
def post_announcement(request, enrollment_id):
    """Post announcement to Google Classroom"""
    try:
        enrollment = Enrollment.objects.get(id=enrollment_id)
        
        if not enrollment.google_classroom_id:
            return Response(
                {'error': 'No classroom found for this enrollment'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        text = request.data.get('text')
        if not text:
            return Response(
                {'error': 'Announcement text is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        manager = GoogleClassroomManager()
        announcement = manager.create_announcement(
            enrollment.google_classroom_id,
            text
        )
        
        return Response({
            'message': 'Announcement posted successfully',
            'announcement': {
                'id': announcement['id'],
                'text': announcement['text']
            }
        })
        
    except Enrollment.DoesNotExist:
        return Response(
            {'error': 'Enrollment not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error posting announcement: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# Google Calendar & Meet Views
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsTutor | IsAdmin])
def create_session_event(request, session_id):
    """Create Google Calendar event with Meet link for session"""
    try:
        session = Session.objects.get(id=session_id)
        
        # Check permissions
        if request.user.role == 'tutor' and session.enrollment.tutor.user != request.user:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if session.google_calendar_event_id:
            return Response(
                {'error': 'Calendar event already exists for this session'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        event = create_calendar_event_for_session(session)
        
        return Response({
            'message': 'Calendar event created successfully',
            'event': {
                'id': event['id'],
                'meet_link': event['meet_link'],
                'html_link': event['html_link']
            }
        })
        
    except Session.DoesNotExist:
        return Response(
            {'error': 'Session not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error creating calendar event: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_instant_meet(request):
    """Generate an instant Google Meet link"""
    try:
        title = request.data.get('title', 'Instant Meeting')
        
        meet_manager = GoogleMeetManager()
        event = meet_manager.generate_instant_meet(title)
        
        return Response({
            'meet_link': event['meet_link'],
            'event_link': event['html_link']
        })
        
    except Exception as e:
        logger.error(f"Error generating instant meet: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def check_availability(request):
    """Check tutor availability for a time slot"""
    try:
        tutor_email = request.data.get('tutor_email')
        start_time = request.data.get('start_time')
        end_time = request.data.get('end_time')
        
        if not all([tutor_email, start_time, end_time]):
            return Response(
                {'error': 'tutor_email, start_time, and end_time are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from datetime import datetime
        start_dt = datetime.fromisoformat(start_time)
        end_dt = datetime.fromisoformat(end_time)
        
        is_available = check_tutor_availability(tutor_email, start_dt, end_dt)
        
        return Response({
            'available': is_available,
            'tutor_email': tutor_email,
            'time_slot': {
                'start': start_time,
                'end': end_time
            }
        })
        
    except Exception as e:
        logger.error(f"Error checking availability: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_calendar_events(request):
    """List calendar events for authenticated user"""
    try:
        manager = GoogleCalendarManager()
        
        # Get time range from query params
        time_min = request.query_params.get('time_min')
        time_max = request.query_params.get('time_max')
        
        from datetime import datetime
        if time_min:
            time_min = datetime.fromisoformat(time_min)
        if time_max:
            time_max = datetime.fromisoformat(time_max)
        
        events = manager.list_events(time_min, time_max)
        
        return Response({
            'events': events
        })
        
    except Exception as e:
        logger.error(f"Error listing calendar events: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# Integration Status View
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def integration_status(request):
    """Check Google integration status for current user"""
    try:
        has_credentials = bool(GoogleOAuthManager.load_credentials(request.user))
        
        return Response({
            'google_connected': has_credentials,
            'user': {
                'email': request.user.email,
                'role': request.user.role
            }
        })
        
    except Exception as e:
        logger.error(f"Error checking integration status: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )