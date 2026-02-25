from django.utils.deprecation import MiddlewareMixin
from audit.utils import audit_log


class AuditMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        action = getattr(request, 'audit_action', None)
        resource_type = getattr(request, 'audit_resource_type', None)
        if action and resource_type and response.status_code < 400:
            audit_log(
                request,
                action=action,
                resource_type=resource_type,
                resource_id=getattr(request, 'audit_resource_id', None),
                patient=getattr(request, 'audit_patient', None),
                visit=getattr(request, 'audit_visit', None),
            )
        return response