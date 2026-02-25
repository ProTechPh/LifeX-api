from audit.models import AuditLog


def audit_log(request, action, resource_type, resource_id=None, patient=None, visit=None):
    user = getattr(request, 'user', None)
    ip = request.META.get('REMOTE_ADDR') if request else None
    user_agent = request.META.get('HTTP_USER_AGENT') if request else None
    AuditLog.objects.create(
        user=user if user and user.is_authenticated else None,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        patient=patient,
        visit=visit,
        ip_address=ip,
        user_agent=user_agent,
    )