from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from accounts.views import (
    LoginView,
    FaceChallengeView,
    FaceLoginView,
    IDScanInitiateView,
    IDScanLoginView,
    SetPasswordView,
    SendSetPasswordView,
    MeView,
)

urlpatterns = [
    path('me', MeView.as_view(), name='me'),
    path('login', LoginView.as_view(), name='login'),
    path('refresh', TokenRefreshView.as_view(), name='token_refresh'),
    path('face-challenge', FaceChallengeView.as_view(), name='face_challenge'),
    path('face-login', FaceLoginView.as_view(), name='face_login'),
    path('id-scan/initiate', IDScanInitiateView.as_view(), name='id_scan_initiate'),
    path('id-scan/login', IDScanLoginView.as_view(), name='id_scan_login'),
    path('set-password', SetPasswordView.as_view(), name='set_password'),
    path('send-set-password', SendSetPasswordView.as_view(), name='send_set_password'),
]
