from django.urls import path
from clinic.nurse_views import VitalsCreateView, ReadyForDoctorView, AssignDoctorView

urlpatterns = [
    path('vitals', VitalsCreateView.as_view(), name='vitals_create'),
    path('queue/<uuid:queue_id>/ready-for-doctor', ReadyForDoctorView.as_view(), name='queue_ready_for_doctor'),
    path('queue/<uuid:queue_id>/assign-doctor', AssignDoctorView.as_view(), name='queue_assign_doctor'),
]