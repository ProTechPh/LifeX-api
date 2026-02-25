from django.urls import path
from clinic.doctor_views import VisitStartView, VisitFinalizeView, VisitDetailView

urlpatterns = [
    path('visits/start', VisitStartView.as_view(), name='visit_start'),
    path('visits/<uuid:visit_id>', VisitDetailView.as_view(), name='visit_detail'),
    path('visits/<uuid:visit_id>/finalize', VisitFinalizeView.as_view(), name='visit_finalize'),
]
