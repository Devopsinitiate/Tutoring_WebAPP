# backend/integrations/urls.py

from django.urls import path
from .views import (
    google_oauth_authorize, google_oauth_callback, google_oauth_revoke,
    create_classroom, get_classroom_details, sync_assignment,
    post_announcement, create_session_event, generate_instant_meet,
    check_availability, list_calendar_events, integration_status
)

app_name = 'integrations'

urlpatterns = [
    # OAuth
    path('google/authorize/', google_oauth_authorize, name='google-authorize'),
    path('google/callback/', google_oauth_callback, name='google-callback'),
    path('google/revoke/', google_oauth_revoke, name='google-revoke'),
    path('google/status/', integration_status, name='integration-status'),
    
    # Google Classroom
    path('classroom/create/<uuid:enrollment_id>/', create_classroom, name='create-classroom'),
    path('classroom/<uuid:enrollment_id>/', get_classroom_details, name='classroom-details'),
    path('classroom/assignment/<uuid:assignment_id>/sync/', sync_assignment, name='sync-assignment'),
    path('classroom/<uuid:enrollment_id>/announcement/', post_announcement, name='post-announcement'),
    
    # Google Calendar & Meet
    path('calendar/session/<uuid:session_id>/create/', create_session_event, name='create-session-event'),
    path('calendar/events/', list_calendar_events, name='list-calendar-events'),
    path('meet/instant/', generate_instant_meet, name='instant-meet'),
    path('calendar/check-availability/', check_availability, name='check-availability'),
]