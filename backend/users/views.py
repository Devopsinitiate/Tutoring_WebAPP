# backend/users/views.py

from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import logout
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta
import secrets

from .models import (
    User, Parent, Learner, Tutor, TutorReview,
    EmailVerificationToken, PasswordResetToken
)
from .serializers import (
    UserSerializer, UserRegistrationSerializer, LoginSerializer,
    PasswordChangeSerializer, PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer, ParentSerializer,
    ParentCreateUpdateSerializer, LearnerSerializer,
    LearnerCreateSerializer, TutorSerializer,
    TutorCreateUpdateSerializer, TutorListSerializer,
    TutorReviewSerializer, EmailVerificationSerializer,
    UserProfileSerializer
)
from .permissions import (
    IsParent, IsTutor, IsAdmin, IsOwnerOrAdmin,
    IsParentOfLearner
)


class RegistrationView(generics.CreateAPIView):
    """User registration endpoint"""
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            },
            'message': 'Registration successful. Please check your email to verify your account.'
        }, status=status.HTTP_201_CREATED)


class LoginView(generics.GenericAPIView):
    """User login endpoint"""
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        
        # Update last login IP
        user.last_login_ip = self.get_client_ip(request)
        user.save(update_fields=['last_login_ip', 'last_login'])
        
        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        })
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class LogoutView(generics.GenericAPIView):
    """User logout endpoint"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            refresh_token = request.data.get("refresh_token")
            token = RefreshToken(refresh_token)
            token.blacklist()
            logout(request)
            return Response({"message": "Logout successful"}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Get and update current user profile"""
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user


class PasswordChangeView(generics.GenericAPIView):
    """Change password for authenticated user"""
    serializer_class = PasswordChangeSerializer
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        return Response({"message": "Password changed successfully"}, status=status.HTTP_200_OK)


class PasswordResetRequestView(generics.GenericAPIView):
    """Request password reset"""
    serializer_class = PasswordResetRequestSerializer
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        email = serializer.validated_data['email']
        try:
            user = User.objects.get(email=email)
            
            # Create reset token
            token = secrets.token_urlsafe(32)
            PasswordResetToken.objects.create(
                user=user,
                token=token,
                expires_at=timezone.now() + timedelta(hours=2)
            )
            
            # TODO: Send reset email
            
        except User.DoesNotExist:
            pass  # Don't reveal if user exists
        
        return Response({
            "message": "If an account exists with this email, a password reset link has been sent."
        }, status=status.HTTP_200_OK)


class PasswordResetConfirmView(generics.GenericAPIView):
    """Confirm password reset with token"""
    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        token = serializer.validated_data['token']
        new_password = serializer.validated_data['new_password']
        
        try:
            token_obj = PasswordResetToken.objects.get(token=token)
            
            if not token_obj.is_valid():
                return Response(
                    {"error": "Token is invalid or expired"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            user = token_obj.user
            user.set_password(new_password)
            user.save()
            
            token_obj.is_used = True
            token_obj.save()
            
            return Response({"message": "Password reset successful"}, status=status.HTTP_200_OK)
            
        except PasswordResetToken.DoesNotExist:
            return Response(
                {"error": "Invalid token"},
                status=status.HTTP_400_BAD_REQUEST
            )


class EmailVerificationView(generics.GenericAPIView):
    """Verify email address"""
    serializer_class = EmailVerificationSerializer
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        token = serializer.validated_data['token']
        token_obj = EmailVerificationToken.objects.get(token=token)
        
        user = token_obj.user
        user.is_email_verified = True
        user.save()
        
        token_obj.is_used = True
        token_obj.save()
        
        return Response({"message": "Email verified successfully"}, status=status.HTTP_200_OK)


class ParentViewSet(viewsets.ModelViewSet):
    """ViewSet for Parent profiles"""
    permission_classes = [IsAuthenticated, IsParent | IsAdmin]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ParentCreateUpdateSerializer
        return ParentSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Parent.objects.all()
        return Parent.objects.filter(user=user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class LearnerViewSet(viewsets.ModelViewSet):
    """ViewSet for Learners"""
    permission_classes = [IsAuthenticated, IsParent | IsAdmin]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return LearnerCreateSerializer
        return LearnerSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Learner.objects.all()
        elif user.role == 'parent':
            return Learner.objects.filter(parent__user=user)
        return Learner.objects.none()
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate a learner"""
        learner = self.get_object()
        learner.is_active = False
        learner.save()
        return Response({"message": "Learner deactivated successfully"})
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate a learner"""
        learner = self.get_object()
        learner.is_active = True
        learner.save()
        return Response({"message": "Learner activated successfully"})


class TutorViewSet(viewsets.ModelViewSet):
    """ViewSet for Tutors"""
    
    def get_serializer_class(self):
        if self.action == 'list':
            return TutorListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return TutorCreateUpdateSerializer
        return TutorSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsTutor() | IsAdmin()]
        return [IsAuthenticated()]
    
    def get_queryset(self):
        queryset = Tutor.objects.all()
        
        # Filter for public listing
        if self.action == 'list':
            queryset = queryset.filter(is_verified=True, is_available=True)
            
            # Apply filters
            subjects = self.request.query_params.get('subjects')
            min_rate = self.request.query_params.get('min_rate')
            max_rate = self.request.query_params.get('max_rate')
            min_rating = self.request.query_params.get('min_rating')
            
            if subjects:
                # TODO: Implement JSON field filtering
                pass
            if min_rate:
                queryset = queryset.filter(hourly_rate__gte=min_rate)
            if max_rate:
                queryset = queryset.filter(hourly_rate__lte=max_rate)
            if min_rating:
                queryset = queryset.filter(rating__gte=min_rating)
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['get'])
    def reviews(self, request, pk=None):
        """Get all reviews for a tutor"""
        tutor = self.get_object()
        reviews = TutorReview.objects.filter(tutor=tutor, is_active=True)
        serializer = TutorReviewSerializer(reviews, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsAdmin])
    def verify(self, request, pk=None):
        """Verify a tutor (admin only)"""
        tutor = self.get_object()
        tutor.is_verified = True
        tutor.background_check_status = 'verified'
        tutor.background_check_date = timezone.now().date()
        tutor.save()
        return Response({"message": "Tutor verified successfully"})


class TutorReviewViewSet(viewsets.ModelViewSet):
    """ViewSet for Tutor Reviews"""
    serializer_class = TutorReviewSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return TutorReview.objects.all()
        elif user.role == 'parent':
            return TutorReview.objects.filter(parent__user=user)
        elif user.role == 'tutor':
            return TutorReview.objects.filter(tutor__user=user)
        return TutorReview.objects.none()
    
    def perform_create(self, serializer):
        if self.request.user.role == 'parent':
            serializer.save(parent=self.request.user.parent_profile)
        else:
            serializer.save()