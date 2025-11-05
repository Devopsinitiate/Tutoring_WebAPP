# backend/integrations/google_classroom.py

from googleapiclient.errors import HttpError
from .oauth import GoogleServiceBuilder, GoogleOAuthManager
import logging
from django.utils import timezone

logger = logging.getLogger(__name__)


class GoogleClassroomManager:
    """Manage Google Classroom operations"""
    
    def __init__(self, credentials=None):
        """Initialize with optional credentials"""
        self.credentials = credentials or GoogleOAuthManager.get_service_account_credentials()
        self.service = GoogleServiceBuilder.build_classroom_service(self.credentials)
    
    def create_course(self, enrollment):
        """
        Create a Google Classroom course for an enrollment
        
        Args:
            enrollment: Enrollment model instance
            
        Returns:
            dict: Course details including ID and link
        """
        try:
            # Prepare course data
            course_data = {
                'name': f"{enrollment.learner.full_name} - {', '.join([s.get('subject', '') for s in enrollment.subjects])}",
                'section': f"Tutor: {enrollment.tutor.user.full_name}",
                'description': f"Private tutoring session for {enrollment.learner.full_name}",
                'descriptionHeading': 'Course Description',
                'room': 'Online',
                'ownerId': 'me',  # Service account or authenticated user
                'courseState': 'ACTIVE'
            }
            
            # Create course
            course = self.service.courses().create(body=course_data).execute()
            
            logger.info(f"Created classroom {course['id']} for enrollment {enrollment.id}")
            
            # Add tutor as teacher
            self.add_teacher(course['id'], enrollment.tutor.user.email)
            
            # Add parent as guardian (if possible)
            try:
                self.add_guardian(course['id'], enrollment.parent.user.email)
            except Exception as e:
                logger.warning(f"Could not add parent as guardian: {e}")
            
            return {
                'id': course['id'],
                'name': course['name'],
                'link': course.get('alternateLink'),
                'enrollment_code': course.get('enrollmentCode'),
                'state': course['courseState']
            }
            
        except HttpError as e:
            logger.error(f"Error creating classroom: {e}")
            raise
    
    def add_teacher(self, course_id, email):
        """Add a teacher to the course"""
        try:
            teacher = {
                'userId': email
            }
            
            result = self.service.courses().teachers().create(
                courseId=course_id,
                body=teacher
            ).execute()
            
            logger.info(f"Added teacher {email} to course {course_id}")
            return result
            
        except HttpError as e:
            if e.resp.status == 409:
                logger.info(f"Teacher {email} already exists in course {course_id}")
            else:
                logger.error(f"Error adding teacher: {e}")
                raise
    
    def add_student(self, course_id, email):
        """Add a student to the course"""
        try:
            student = {
                'userId': email
            }
            
            result = self.service.courses().students().create(
                courseId=course_id,
                body=student
            ).execute()
            
            logger.info(f"Added student {email} to course {course_id}")
            return result
            
        except HttpError as e:
            if e.resp.status == 409:
                logger.info(f"Student {email} already exists in course {course_id}")
            else:
                logger.error(f"Error adding student: {e}")
                raise
    
    def add_guardian(self, course_id, email):
        """Add a guardian to monitor the course"""
        try:
            # Note: Guardian invitations require special setup
            guardian_invitation = {
                'studentId': course_id,
                'invitedEmailAddress': email
            }
            
            result = self.service.userProfiles().guardianInvitations().create(
                studentId=course_id,
                body=guardian_invitation
            ).execute()
            
            logger.info(f"Sent guardian invitation to {email} for course {course_id}")
            return result
            
        except HttpError as e:
            logger.error(f"Error adding guardian: {e}")
            raise
    
    def create_assignment(self, course_id, assignment_data):
        """
        Create an assignment in Google Classroom
        
        Args:
            course_id: Google Classroom course ID
            assignment_data: Assignment details from Assignment model
            
        Returns:
            dict: Created assignment details
        """
        try:
            coursework = {
                'title': assignment_data['title'],
                'description': assignment_data.get('description', ''),
                'workType': 'ASSIGNMENT',
                'state': 'PUBLISHED',
                'maxPoints': assignment_data.get('points_possible', 100),
                'dueDate': {
                    'year': assignment_data['due_date'].year,
                    'month': assignment_data['due_date'].month,
                    'day': assignment_data['due_date'].day
                },
                'dueTime': {
                    'hours': assignment_data['due_date'].hour,
                    'minutes': assignment_data['due_date'].minute
                }
            }
            
            # Add materials if any
            if assignment_data.get('materials'):
                coursework['materials'] = assignment_data['materials']
            
            result = self.service.courses().courseWork().create(
                courseId=course_id,
                body=coursework
            ).execute()
            
            logger.info(f"Created assignment {result['id']} in course {course_id}")
            return result
            
        except HttpError as e:
            logger.error(f"Error creating assignment: {e}")
            raise
    
    def get_assignment_submissions(self, course_id, coursework_id):
        """Get all submissions for an assignment"""
        try:
            submissions = []
            page_token = None
            
            while True:
                response = self.service.courses().courseWork().studentSubmissions().list(
                    courseId=course_id,
                    courseWorkId=coursework_id,
                    pageToken=page_token
                ).execute()
                
                submissions.extend(response.get('studentSubmissions', []))
                
                page_token = response.get('nextPageToken')
                if not page_token:
                    break
            
            return submissions
            
        except HttpError as e:
            logger.error(f"Error getting submissions: {e}")
            raise
    
    def grade_submission(self, course_id, coursework_id, submission_id, grade, feedback=None):
        """Grade a student submission"""
        try:
            submission_data = {
                'assignedGrade': grade,
                'draftGrade': grade
            }
            
            result = self.service.courses().courseWork().studentSubmissions().patch(
                courseId=course_id,
                courseWorkId=coursework_id,
                id=submission_id,
                updateMask='assignedGrade,draftGrade',
                body=submission_data
            ).execute()
            
            # Return graded submission
            returned = self.service.courses().courseWork().studentSubmissions().return_(
                courseId=course_id,
                courseWorkId=coursework_id,
                id=submission_id
            ).execute()
            
            # Add feedback if provided
            if feedback:
                self.add_feedback(course_id, coursework_id, submission_id, feedback)
            
            logger.info(f"Graded submission {submission_id} in course {course_id}")
            return returned
            
        except HttpError as e:
            logger.error(f"Error grading submission: {e}")
            raise
    
    def add_feedback(self, course_id, coursework_id, submission_id, feedback_text):
        """Add feedback to a submission"""
        try:
            feedback = {
                'text': feedback_text
            }
            
            result = self.service.courses().courseWork().studentSubmissions().modifyAttachments(
                courseId=course_id,
                courseWorkId=coursework_id,
                id=submission_id,
                body={'addAttachments': [{'driveFile': {'title': 'Feedback', 'alternateLink': feedback_text}}]}
            ).execute()
            
            logger.info(f"Added feedback to submission {submission_id}")
            return result
            
        except HttpError as e:
            logger.error(f"Error adding feedback: {e}")
            raise
    
    def create_announcement(self, course_id, text, materials=None):
        """Post an announcement to the course"""
        try:
            announcement = {
                'text': text,
                'state': 'PUBLISHED'
            }
            
            if materials:
                announcement['materials'] = materials
            
            result = self.service.courses().announcements().create(
                courseId=course_id,
                body=announcement
            ).execute()
            
            logger.info(f"Posted announcement to course {course_id}")
            return result
            
        except HttpError as e:
            logger.error(f"Error creating announcement: {e}")
            raise
    
    def get_course_details(self, course_id):
        """Get details of a course"""
        try:
            course = self.service.courses().get(id=course_id).execute()
            return course
        except HttpError as e:
            logger.error(f"Error getting course details: {e}")
            raise
    
    def list_courses(self):
        """List all courses"""
        try:
            courses = []
            page_token = None
            
            while True:
                response = self.service.courses().list(
                    pageToken=page_token,
                    pageSize=100
                ).execute()
                
                courses.extend(response.get('courses', []))
                
                page_token = response.get('nextPageToken')
                if not page_token:
                    break
            
            return courses
            
        except HttpError as e:
            logger.error(f"Error listing courses: {e}")
            raise
    
    def archive_course(self, course_id):
        """Archive a course"""
        try:
            course = {
                'courseState': 'ARCHIVED'
            }
            
            result = self.service.courses().patch(
                id=course_id,
                updateMask='courseState',
                body=course
            ).execute()
            
            logger.info(f"Archived course {course_id}")
            return result
            
        except HttpError as e:
            logger.error(f"Error archiving course: {e}")
            raise
    
    def delete_course(self, course_id):
        """Delete a course"""
        try:
            self.service.courses().delete(id=course_id).execute()
            logger.info(f"Deleted course {course_id}")
            return True
        except HttpError as e:
            logger.error(f"Error deleting course: {e}")
            raise


# Helper functions for Django integration
def create_classroom_for_enrollment(enrollment):
    """
    Create Google Classroom for an enrollment and update enrollment record
    
    Args:
        enrollment: Enrollment model instance
        
    Returns:
        dict: Course details
    """
    manager = GoogleClassroomManager()
    
    try:
        course = manager.create_course(enrollment)
        
        # Update enrollment with classroom info
        enrollment.google_classroom_id = course['id']
        enrollment.google_classroom_link = course['link']
        enrollment.save(update_fields=['google_classroom_id', 'google_classroom_link'])
        
        return course
    except Exception as e:
        logger.error(f"Failed to create classroom for enrollment {enrollment.id}: {e}")
        raise


def sync_assignment_to_classroom(assignment):
    """
    Sync assignment to Google Classroom
    
    Args:
        assignment: Assignment model instance
        
    Returns:
        dict: Created coursework details
    """
    if not assignment.enrollment.google_classroom_id:
        raise ValueError("Enrollment doesn't have a Google Classroom")
    
    manager = GoogleClassroomManager()
    
    assignment_data = {
        'title': assignment.title,
        'description': assignment.description,
        'points_possible': assignment.points_possible,
        'due_date': assignment.due_date
    }
    
    try:
        coursework = manager.create_assignment(
            assignment.enrollment.google_classroom_id,
            assignment_data
        )
        
        # Update assignment with classroom ID
        assignment.google_classroom_assignment_id = coursework['id']
        assignment.save(update_fields=['google_classroom_assignment_id'])
        
        return coursework
    except Exception as e:
        logger.error(f"Failed to sync assignment {assignment.id} to classroom: {e}")
        raise