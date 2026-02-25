from django.urls import path
from accounts.views import AdminUserListView, AdminUserRoleUpdateView, AuditLogListView, AdminStatsView

urlpatterns = [
    path('users', AdminUserListView.as_view(), name='admin_users'),
    path('users/<uuid:user_id>/role', AdminUserRoleUpdateView.as_view(), name='admin_user_role'),
    path('audit-logs', AuditLogListView.as_view(), name='admin_audit_logs'),
    path('stats', AdminStatsView.as_view(), name='admin_stats'),
]