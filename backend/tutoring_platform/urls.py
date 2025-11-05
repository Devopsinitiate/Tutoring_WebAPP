# backend/tutoring_platform/urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # API Authentication
    path('api/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    
    # API Endpoints
    path('api/users/', include('users.urls')),
    path('api/enrollments/', include('enrollments.urls')),
    path('api/sessions/', include('sessions.urls')),
    path('api/payments/', include('payments.urls')),
    path('api/integrations/', include('integrations.urls')),  # Added Google integrations
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
    # Debug toolbar
    try:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns
    except ImportError:
        pass

# Customize admin site
admin.site.site_header = 'Tutoring Platform Administration'
admin.site.site_title = 'Tutoring Platform Admin'
admin.site.index_title = 'Welcome to Tutoring Platform Admin Panel'
    
#     # API Endpoints
#     path('api/users/', include('users.urls')),
#     path('api/enrollments/', include('enrollments.urls')),
#     path('api/sessions/', include('sessions.urls')),
#     path('api/payments/', include('payments.urls')),
# ]

# # Serve media files in development
# if settings.DEBUG:
#     urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
#     urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
#     # Debug toolbar
#     try:
#         import debug_toolbar
#         urlpatterns = [
#             path('__debug__/', include(debug_toolbar.urls)),
#         ] + urlpatterns
#     except ImportError:
#         pass

# # Customize admin site
# admin.site.site_header = 'Tutoring Platform Administration'
# admin.site.site_title = 'Tutoring Platform Admin'
# admin.site.index_title = 'Welcome to Tutoring Platform Admin Panel'