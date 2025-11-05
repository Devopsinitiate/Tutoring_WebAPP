# backend/users/permissions.py

from rest_framework import permissions


class IsParent(permissions.BasePermission):
    """Permission check for parent role"""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'parent'


class IsTutor(permissions.BasePermission):
    """Permission check for tutor role"""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'tutor'


class IsAdmin(permissions.BasePermission):
    """Permission check for admin role"""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'admin'


class IsOwnerOrAdmin(permissions.BasePermission):
    """Permission check for owner or admin"""
    
    def has_object_permission(self, request, view, obj):
        # Admin can access everything
        if request.user.role == 'admin':
            return True
        
        # Check if user is the owner
        if hasattr(obj, 'user'):
            return obj.user == request.user
        elif hasattr(obj, 'parent'):
            return obj.parent.user == request.user
        
        return False


class IsParentOfLearner(permissions.BasePermission):
    """Check if user is the parent of the learner"""
    
    def has_object_permission(self, request, view, obj):
        if request.user.role == 'admin':
            return True
        
        if request.user.role == 'parent':
            return obj.parent.user == request.user
        
        return False


class IsTutorOfEnrollment(permissions.BasePermission):
    """Check if user is the tutor of the enrollment"""
    
    def has_object_permission(self, request, view, obj):
        if request.user.role == 'admin':
            return True
        
        if request.user.role == 'tutor':
            # Check if obj has enrollment attribute (for sessions, assignments, etc.)
            if hasattr(obj, 'enrollment'):
                return obj.enrollment.tutor.user == request.user
            # Check if obj is enrollment itself
            elif hasattr(obj, 'tutor'):
                return obj.tutor.user == request.user
        
        return False


class IsParentOrTutorOrAdmin(permissions.BasePermission):
    """Allow access to parents, tutors, or admins"""
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and 
            request.user.role in ['parent', 'tutor', 'admin']
        )


class ReadOnly(permissions.BasePermission):
    """Read-only permission"""
    
    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS