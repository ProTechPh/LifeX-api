from django.urls import path
from patients.views import FaceEnrollView

urlpatterns = [
    path('enroll', FaceEnrollView.as_view(), name='face_enroll'),
]