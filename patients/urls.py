from django.urls import path
from patients.views import PatientDetailView, PatientSearchView, PatientHistoryView, PatientMeView

urlpatterns = [
    path('me', PatientMeView.as_view(), name='patients_me'),
    path('search', PatientSearchView.as_view(), name='patients_search'),
    path('<uuid:patient_id>', PatientDetailView.as_view(), name='patients_detail'),
    path('<uuid:patient_id>/history', PatientHistoryView.as_view(), name='patients_history'),
]
