from django.urls import path
from patients.registration_views import StartDiditView, DiditCallbackView, DiditStatusView, RegistrationCompleteView

urlpatterns = [
    path('start-didit', StartDiditView.as_view(), name='start_didit'),
    path('didit-callback', DiditCallbackView.as_view(), name='didit_callback'),
    path('didit-status', DiditStatusView.as_view(), name='didit_status'),
    path('complete', RegistrationCompleteView.as_view(), name='registration_complete'),
]