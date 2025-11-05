
from google.oauth2 import service_account
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from django.conf import settings
import os
import pickle
import logging

logger = logging.getLogger(__name__)


class GoogleOAuthManager:
    """Manage Google OAuth authentication"""
    
    # OAuth 2.0 scopes
    SCOPES = [
        'https://www.googleapis.com/auth/classroom.courses',
        'https://www.googleapis.com/auth/classroom.rosters',
        'https://www.googleapis.com/auth/classroom.coursework.students',
        'https://www.googleapis.com/auth/classroom.coursework.me',
        'https://www.googleapis.com/auth/calendar',
        'https://www.googleapis.com/auth/calendar.events',
        'https://www.googleapis.com/auth/userinfo.email',
        'https://www.googleapis.com/auth/userinfo.profile',
    ]
    
    @staticmethod
    def get_service_account_credentials():
        """Get credentials from service account"""
        try:
            credentials = service_account.Credentials.from_service_account_file(
                settings.GOOGLE_SERVICE_ACCOUNT_FILE,
                scopes=GoogleOAuthManager.SCOPES
            )
            
            # Impersonate user if configured
            if hasattr(settings, 'GOOGLE_IMPERSONATE_USER'):
                credentials = credentials.with_subject(settings.GOOGLE_IMPERSONATE_USER)
            
            return credentials
        except Exception as e:
            logger.error(f"Error loading service account credentials: {e}")
            raise
    
    @staticmethod
    def get_oauth_flow(redirect_uri=None):
        """Create OAuth flow for user authentication"""
        if redirect_uri is None:
            redirect_uri = settings.GOOGLE_REDIRECT_URI
        
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [redirect_uri]
                }
            },
            scopes=GoogleOAuthManager.SCOPES,
            redirect_uri=redirect_uri
        )
        
        return flow
    
    @staticmethod
    def get_authorization_url(state=None):
        """Get authorization URL for user to grant access"""
        flow = GoogleOAuthManager.get_oauth_flow()
        
        auth_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            state=state,
            prompt='consent'
        )
        
        return auth_url, state
    
    @staticmethod
    def exchange_code_for_credentials(code):
        """Exchange authorization code for credentials"""
        flow = GoogleOAuthManager.get_oauth_flow()
        flow.fetch_token(code=code)
        
        return flow.credentials
    
    @staticmethod
    def save_credentials(user, credentials):
        """Save user credentials to database or file"""
        from users.models import User
        
        # Serialize credentials
        creds_data = {
            'token': credentials.token,
            'refresh_token': credentials.refresh_token,
            'token_uri': credentials.token_uri,
            'client_id': credentials.client_id,
            'client_secret': credentials.client_secret,
            'scopes': credentials.scopes
        }
        
        # Store in user metadata
        if not hasattr(user, 'google_credentials'):
            user.google_credentials = {}
        
        user.google_credentials = creds_data
        user.save(update_fields=['google_credentials'])
        
        return True
    
    @staticmethod
    def load_credentials(user):
        """Load user credentials from database"""
        from google.oauth2.credentials import Credentials
        
        if not hasattr(user, 'google_credentials') or not user.google_credentials:
            return None
        
        creds_data = user.google_credentials
        
        credentials = Credentials(
            token=creds_data.get('token'),
            refresh_token=creds_data.get('refresh_token'),
            token_uri=creds_data.get('token_uri'),
            client_id=creds_data.get('client_id'),
            client_secret=creds_data.get('client_secret'),
            scopes=creds_data.get('scopes')
        )
        
        # Refresh if expired
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            GoogleOAuthManager.save_credentials(user, credentials)
        
        return credentials
    
    @staticmethod
    def revoke_credentials(user):
        """Revoke user credentials"""
        credentials = GoogleOAuthManager.load_credentials(user)
        
        if credentials:
            try:
                credentials.revoke(Request())
            except Exception as e:
                logger.error(f"Error revoking credentials: {e}")
        
        user.google_credentials = {}
        user.save(update_fields=['google_credentials'])
        
        return True


class GoogleServiceBuilder:
    """Build Google API service clients"""
    
    @staticmethod
    def build_service(service_name, version, credentials=None):
        """Build a Google API service"""
        if credentials is None:
            credentials = GoogleOAuthManager.get_service_account_credentials()
        
        try:
            service = build(service_name, version, credentials=credentials)
            return service
        except Exception as e:
            logger.error(f"Error building {service_name} service: {e}")
            raise
    
    @staticmethod
    def build_classroom_service(credentials=None):
        """Build Google Classroom service"""
        return GoogleServiceBuilder.build_service('classroom', 'v1', credentials)
    
    @staticmethod
    def build_calendar_service(credentials=None):
        """Build Google Calendar service"""
        return GoogleServiceBuilder.build_service('calendar', 'v3', credentials)
    
    @staticmethod
    def build_people_service(credentials=None):
        """Build Google People service"""
        return GoogleServiceBuilder.build_service('people', 'v1', credentials)


# Utility functions
def get_user_email_from_credentials(credentials):
    """Get user email from credentials"""
    try:
        service = GoogleServiceBuilder.build_people_service(credentials)
        profile = service.people().get(
            resourceName='people/me',
            personFields='emailAddresses'
        ).execute()
        
        email_addresses = profile.get('emailAddresses', [])
        if email_addresses:
            return email_addresses[0].get('value')
        
        return None
    except Exception as e:
        logger.error(f"Error getting user email: {e}")
        return None