from django.urls import path
from .views import RegisterView, EmailTokenObtainPairView, UserViewSet, UserUpdateView,UserDeleteView,UpdatePasswordView, CurrentUserView
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,      
    TokenVerifyView,       
)

urlpatterns = [
    path('auth/login', EmailTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/verify', TokenVerifyView.as_view(), name='token_verify'),
    path('auth/register', RegisterView.as_view(), name='register'),
    path('auth/get-objects', UserViewSet.as_view({'get': 'list'}), name='get_users'),
    
    
    path('auth/current-user', CurrentUserView.as_view(), name='get_user'),
    path("auth/users/update-password", UpdatePasswordView.as_view(), name="update-password"),
    path("auth/users/update/<int:pk>", UserUpdateView.as_view(), name="user-update"), 
    path("auth/users/delete/<int:pk>", UserDeleteView.as_view(), name="user-delete"),
    
]
