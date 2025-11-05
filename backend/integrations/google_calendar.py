# backend/integrations/google_calendar.py

from googleapiclient.errors import HttpError
from .oauth import GoogleServiceBuilder, GoogleOAuthManager
import logging
from datetime import datetime, timedelta
from django.utils import timezone as django_timezone

logger = logging.getLogger(__name__)


class GoogleCalendarManager:
    """Manage Google Calendar operations"""
    
    def __init__(self, credentials=None):
        """Initialize with optional credentials"""
        self.credentials = credentials or GoogleOAuthManager.get_service_account_credentials()
        self.service = GoogleServiceBuilder.build_calendar_service(self.credentials)
    
    def create_event_with_meet(self, session_data):
        """
        Create a calendar event with Google Meet link
        
        Args:
            session_data: dict containing session details
                - title: str (required)
                - description: str (optional)
                - start_time: datetime (required)
                - end_time: datetime (required)
                - attendees: list of email addresses (optional)
                - session_id: str (required for unique conference ID)
                - timezone: str (optional, defaults to 'UTC')
                - location: str (optional)
                - recurrence: list (optional, RRULE strings)
            
        Returns:
            dict: Event details including Meet link
                - id: str (event ID)
                - meet_link: str (Google Meet URL)
                - html_link: str (calendar event link)
                - status: str (event status)
        """
        try:
            event = {
                'summary': session_data['title'],
                'description': session_data.get('description', ''),
                'start': {
                    'dateTime': session_data['start_time'].isoformat(),
                    'timeZone': session_data.get('timezone', 'UTC'),
                },
                'end': {
                    'dateTime': session_data['end_time'].isoformat(),
                    'timeZone': session_data.get('timezone', 'UTC'),
                },
                'attendees': [
                    {'email': email} for email in session_data.get('attendees', [])
                ],
                'conferenceData': {
                    'createRequest': {
                        'requestId': f"meet-{session_data.get('session_id', 'default')}",
                        'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                    }
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 24 * 60},  # 1 day before
                        {'method': 'popup', 'minutes': 30},  # 30 min before
                    ],
                },
                'guestsCanModify': False,
                'guestsCanInviteOthers': False,
                'guestsCanSeeOtherGuests': True
            }
            
            # Add location if provided
            if session_data.get('location'):
                event['location'] = session_data['location']
            
            # Add recurrence if needed
            if session_data.get('recurrence'):
                event['recurrence'] = session_data['recurrence']
            
            # Create event with conference data (Meet)
            created_event = self.service.events().insert(
                calendarId='primary',
                body=event,
                conferenceDataVersion=1,
                sendUpdates='all'
            ).execute()
            
            logger.info(f"Created calendar event {created_event['id']} with Meet link")
            
            return {
                'id': created_event['id'],
                'meet_link': created_event.get('hangoutLink'),
                'html_link': created_event.get('htmlLink'),
                'status': created_event.get('status')
            }
            
        except HttpError as e:
            logger.error(f"Error creating calendar event: {e}")
            raise
    
    def update_event(self, event_id, updates):
        """
        Update an existing calendar event
        
        Args:
            event_id: str (Google Calendar event ID)
            updates: dict containing fields to update
                - start_time: datetime (optional)
                - end_time: datetime (optional)
                - title: str (optional)
                - description: str (optional)
                - attendees: list of emails (optional)
                - location: str (optional)
        
        Returns:
            dict: Updated event details
        """
        try:
            # Get existing event
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            # Apply updates
            if 'start_time' in updates:
                event['start']['dateTime'] = updates['start_time'].isoformat()
            
            if 'end_time' in updates:
                event['end']['dateTime'] = updates['end_time'].isoformat()
            
            if 'title' in updates:
                event['summary'] = updates['title']
            
            if 'description' in updates:
                event['description'] = updates['description']
            
            if 'attendees' in updates:
                event['attendees'] = [{'email': email} for email in updates['attendees']]
            
            if 'location' in updates:
                event['location'] = updates['location']
            
            # Update event
            updated_event = self.service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event,
                sendUpdates='all'
            ).execute()
            
            logger.info(f"Updated calendar event {event_id}")
            return updated_event
            
        except HttpError as e:
            logger.error(f"Error updating calendar event: {e}")
            raise
    
    def cancel_event(self, event_id):
        """
        Cancel a calendar event
        
        Args:
            event_id: str (Google Calendar event ID)
        
        Returns:
            bool: True if successful
        """
        try:
            # Update status to cancelled
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            event['status'] = 'cancelled'
            
            self.service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event,
                sendUpdates='all'
            ).execute()
            
            logger.info(f"Cancelled calendar event {event_id}")
            return True
            
        except HttpError as e:
            logger.error(f"Error cancelling calendar event: {e}")
            raise
    
    def delete_event(self, event_id):
        """
        Delete a calendar event permanently
        
        Args:
            event_id: str (Google Calendar event ID)
        
        Returns:
            bool: True if successful
        """
        try:
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id,
                sendUpdates='all'
            ).execute()
            
            logger.info(f"Deleted calendar event {event_id}")
            return True
            
        except HttpError as e:
            logger.error(f"Error deleting calendar event: {e}")
            raise
    
    def get_event(self, event_id):
        """
        Get details of a calendar event
        
        Args:
            event_id: str (Google Calendar event ID)
        
        Returns:
            dict: Event details
        """
        try:
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            return event
            
        except HttpError as e:
            logger.error(f"Error getting calendar event: {e}")
            raise
    
    def list_events(self, time_min=None, time_max=None, max_results=100):
        """
        List calendar events within a time range
        
        Args:
            time_min: datetime (optional, defaults to now)
            time_max: datetime (optional, defaults to 30 days from now)
            max_results: int (optional, defaults to 100)
        
        Returns:
            list: List of event dictionaries
        """
        try:
            if time_min is None:
                time_min = django_timezone.now()
            
            if time_max is None:
                time_max = time_min + timedelta(days=30)
            
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=time_min.isoformat(),
                timeMax=time_max.isoformat(),
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            return events
            
        except HttpError as e:
            logger.error(f"Error listing calendar events: {e}")
            raise
    
    def add_attendee(self, event_id, email):
        """
        Add an attendee to an existing event
        
        Args:
            event_id: str (Google Calendar event ID)
            email: str (attendee email address)
        
        Returns:
            dict: Updated event details
        """
        try:
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            attendees = event.get('attendees', [])
            
            # Check if already added
            if not any(a['email'] == email for a in attendees):
                attendees.append({'email': email})
                event['attendees'] = attendees
                
                updated_event = self.service.events().update(
                    calendarId='primary',
                    eventId=event_id,
                    body=event,
                    sendUpdates='all'
                ).execute()
                
                logger.info(f"Added attendee {email} to event {event_id}")
                return updated_event
            
            return event
            
        except HttpError as e:
            logger.error(f"Error adding attendee: {e}")
            raise
    
    def remove_attendee(self, event_id, email):
        """
        Remove an attendee from an event
        
        Args:
            event_id: str (Google Calendar event ID)
            email: str (attendee email address)
        
        Returns:
            dict: Updated event details
        """
        try:
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            attendees = event.get('attendees', [])
            attendees = [a for a in attendees if a['email'] != email]
            event['attendees'] = attendees
            
            updated_event = self.service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event,
                sendUpdates='all'
            ).execute()
            
            logger.info(f"Removed attendee {email} from event {event_id}")
            return updated_event
            
        except HttpError as e:
            logger.error(f"Error removing attendee: {e}")
            raise
    
    def create_recurring_event(self, session_data, recurrence_rule):
        """
        Create a recurring calendar event
        
        Args:
            session_data: dict containing session details
            recurrence_rule: str (RRULE string)
                Example: 'RRULE:FREQ=WEEKLY;COUNT=10;BYDAY=MO,WE'
        
        Returns:
            dict: Event details
        """
        session_data['recurrence'] = [recurrence_rule]
        return self.create_event_with_meet(session_data)
    
    def get_free_busy(self, emails, time_min, time_max):
        """
        Check free/busy status for multiple calendars
        
        Args:
            emails: list of email addresses
            time_min: datetime object
            time_max: datetime object
        
        Returns:
            dict: Free/busy information for each email
                {
                    'email@example.com': {
                        'busy': [{'start': '...', 'end': '...'}]
                    }
                }
        """
        try:
            body = {
                'timeMin': time_min.isoformat(),
                'timeMax': time_max.isoformat(),
                'items': [{'id': email} for email in emails]
            }
            
            result = self.service.freebusy().query(body=body).execute()
            return result.get('calendars', {})
            
        except HttpError as e:
            logger.error(f"Error checking free/busy: {e}")
            raise
    
    def update_event_reminders(self, event_id, reminders):
        """
        Update reminders for an event
        
        Args:
            event_id: str (Google Calendar event ID)
            reminders: list of dicts
                [
                    {'method': 'email', 'minutes': 1440},
                    {'method': 'popup', 'minutes': 30}
                ]
        
        Returns:
            dict: Updated event details
        """
        try:
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            event['reminders'] = {
                'useDefault': False,
                'overrides': reminders
            }
            
            updated_event = self.service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event
            ).execute()
            
            logger.info(f"Updated reminders for event {event_id}")
            return updated_event
            
        except HttpError as e:
            logger.error(f"Error updating reminders: {e}")
            raise


class GoogleMeetManager:
    """Manage Google Meet operations"""
    
    def __init__(self):
        """Initialize Meet manager"""
        self.calendar_manager = GoogleCalendarManager()
    
    def create_meet_link(self, session_data):
        """
        Create a Google Meet link for a session
        
        Args:
            session_data: dict containing session details
                - title: str
                - start_time: datetime
                - end_time: datetime
                - attendees: list of emails
                - session_id: str
        
        Returns:
            str: Google Meet link
        """
        event = self.calendar_manager.create_event_with_meet(session_data)
        return event['meet_link']
    
    def generate_instant_meet(self, title="Instant Meeting"):
        """
        Generate an instant Google Meet link
        
        Args:
            title: str (meeting title, defaults to "Instant Meeting")
        
        Returns:
            dict: Meet link and event details
                - meet_link: str
                - event_link: str
                - event_id: str
        """
        now = django_timezone.now()
        
        session_data = {
            'title': title,
            'start_time': now,
            'end_time': now + timedelta(hours=1),
            'attendees': [],
            'session_id': f"instant-{int(now.timestamp())}"
        }
        
        return self.calendar_manager.create_event_with_meet(session_data)
    
    def update_meet_attendees(self, event_id, attendees):
        """
        Update attendees for a Meet event
        
        Args:
            event_id: str (Google Calendar event ID)
            attendees: list of email addresses
        
        Returns:
            dict: Updated event details
        """
        return self.calendar_manager.update_event(
            event_id, 
            {'attendees': attendees}
        )


# Helper functions for Django integration
def create_calendar_event_for_session(session):
    """
    Create Google Calendar event for a session
    
    Args:
        session: Session model instance
    
    Returns:
        dict: Event and Meet link details
    """
    manager = GoogleCalendarManager()
    
    # Prepare session data
    session_data = {
        'title': session.title,
        'description': session.description or '',
        'start_time': session.scheduled_start,
        'end_time': session.scheduled_end,
        'attendees': [
            session.enrollment.tutor.user.email,
            session.enrollment.parent.user.email
        ],
        'session_id': str(session.id),
        'location': session.location if session.session_type == 'in_person' else 'Online'
    }
    
    try:
        event = manager.create_event_with_meet(session_data)
        
        # Update session with calendar and meet info
        session.google_calendar_event_id = event['id']
        session.google_meet_link = event['meet_link']
        session.save(update_fields=['google_calendar_event_id', 'google_meet_link'])
        
        logger.info(f"Created calendar event for session {session.id}")
        return event
        
    except Exception as e:
        logger.error(f"Failed to create calendar event for session {session.id}: {e}")
        raise


def update_calendar_event_for_session(session, updates):
    """
    Update Google Calendar event when session is modified
    
    Args:
        session: Session model instance
        updates: dict containing update fields
            - start_time: datetime
            - end_time: datetime
            - title: str
            - description: str
    
    Returns:
        dict: Updated event details
    """
    if not session.google_calendar_event_id:
        return create_calendar_event_for_session(session)
    
    manager = GoogleCalendarManager()
    
    try:
        event = manager.update_event(session.google_calendar_event_id, updates)
        logger.info(f"Updated calendar event for session {session.id}")
        return event
        
    except Exception as e:
        logger.error(f"Failed to update calendar event for session {session.id}: {e}")
        raise


def cancel_calendar_event_for_session(session):
    """
    Cancel Google Calendar event when session is cancelled
    
    Args:
        session: Session model instance
    
    Returns:
        bool: Success status
    """
    if not session.google_calendar_event_id:
        return False
    
    manager = GoogleCalendarManager()
    
    try:
        manager.cancel_event(session.google_calendar_event_id)
        logger.info(f"Cancelled calendar event for session {session.id}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to cancel calendar event for session {session.id}: {e}")
        raise


def check_tutor_availability(tutor_email, start_time, end_time):
    """
    Check if a tutor is available during a time slot
    
    Args:
        tutor_email: str (tutor's email address)
        start_time: datetime object
        end_time: datetime object
    
    Returns:
        bool: True if available, False if busy
    """
    manager = GoogleCalendarManager()
    
    try:
        free_busy = manager.get_free_busy([tutor_email], start_time, end_time)
        
        if tutor_email in free_busy:
            busy_periods = free_busy[tutor_email].get('busy', [])
            return len(busy_periods) == 0
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to check availability for {tutor_email}: {e}")
        # Assume available if check fails
        return True


def create_recurring_sessions_calendar(enrollment, schedule):
    """
    Create recurring calendar events for an enrollment
    
    Args:
        enrollment: Enrollment model instance
        schedule: dict with recurrence pattern
            - frequency: str ('DAILY', 'WEEKLY', 'MONTHLY')
            - count: int (number of occurrences)
            - interval: int (every N periods)
            - days: list of str (['MO', 'WE', 'FR'] for weekly)
            - start_time: datetime
            - end_time: datetime
    
    Returns:
        dict: Created event details
    """
    manager = GoogleCalendarManager()
    
    # Build recurrence rule (RRULE)
    freq = schedule.get('frequency', 'WEEKLY')  # DAILY, WEEKLY, MONTHLY
    count = schedule.get('count', 10)  # Number of occurrences
    interval = schedule.get('interval', 1)  # Every N weeks/days
    
    recurrence_rule = f"RRULE:FREQ={freq};COUNT={count};INTERVAL={interval}"
    
    # Add day of week for weekly recurrence
    if freq == 'WEEKLY' and schedule.get('days'):
        days = ','.join(schedule['days'])  # ['MO', 'WE', 'FR']
        recurrence_rule += f";BYDAY={days}"
    
    session_data = {
        'title': f"{enrollment.learner.full_name} - Tutoring Session",
        'description': f"Regular tutoring session with {enrollment.tutor.user.full_name}",
        'start_time': schedule['start_time'],
        'end_time': schedule['end_time'],
        'attendees': [
            enrollment.tutor.user.email,
            enrollment.parent.user.email
        ],
        'session_id': str(enrollment.id)
    }
    
    try:
        event = manager.create_recurring_event(session_data, recurrence_rule)
        logger.info(f"Created recurring calendar events for enrollment {enrollment.id}")
        return event
        
    except Exception as e:
        logger.error(f"Failed to create recurring events for enrollment {enrollment.id}: {e}")
        raise


def get_session_attendees_status(session):
    """
    Get attendance status from calendar event
    
    Args:
        session: Session model instance
    
    Returns:
        dict: Attendee status
            {
                'email@example.com': {
                    'responseStatus': 'accepted',
                    'comment': '...'
                }
            }
    """
    if not session.google_calendar_event_id:
        return {}
    
    manager = GoogleCalendarManager()
    
    try:
        event = manager.get_event(session.google_calendar_event_id)
        attendees = event.get('attendees', [])
        
        status = {}
        for attendee in attendees:
            status[attendee['email']] = {
                'responseStatus': attendee.get('responseStatus', 'needsAction'),
                'comment': attendee.get('comment', '')
            }
        
        return status
        
    except Exception as e:
        logger.error(f"Failed to get attendee status for session {session.id}: {e}")
        return {}