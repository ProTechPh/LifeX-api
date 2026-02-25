from django.urls import path, include
from rest_framework.routers import DefaultRouter
from clinic.queue_views import (
    QueueAddView, QueueAssignNextView, QueueDoctorListView, QueueWaitingAssignmentView,
    QueueStatusUpdateView, QueueCallNextView, QueueMeView, DepartmentViewSet, AvailableDoctorListView,
    MyDoctorQueueView, DashboardStatsView
)

router = DefaultRouter()
router.register('departments', DepartmentViewSet, basename='departments')

urlpatterns = [
    path('', include(router.urls)),
    path('add', QueueAddView.as_view(), name='queue_add'),
    path('assign-next', QueueAssignNextView.as_view(), name='queue_assign_next'),
    path('doctor/me', MyDoctorQueueView.as_view(), name='queue_doctor_me'),
    path('doctor/<uuid:doctor_id>', QueueDoctorListView.as_view(), name='queue_doctor_list'),
    path('waiting-assignment', QueueWaitingAssignmentView.as_view(), name='queue_waiting_assignment'),
    path('<uuid:queue_id>/status', QueueStatusUpdateView.as_view(), name='queue_status_update'),
    path('<uuid:queue_id>/call-next', QueueCallNextView.as_view(), name='queue_call_next'),
    path('me', QueueMeView.as_view(), name='queue_me'),
    path('available-doctors', AvailableDoctorListView.as_view(), name='available_doctors'),
    path('dashboard-stats', DashboardStatsView.as_view(), name='dashboard_stats'),
]