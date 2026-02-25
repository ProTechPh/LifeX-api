from django.utils import timezone
from datetime import timedelta

class UpdateLastActivityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            # Update only if last_activity is older than 1 minute to reduce DB writes
            now = timezone.now()
            last_activity = request.user.last_activity
            
            if not last_activity or (now - last_activity) > timedelta(minutes=1):
                request.user.last_activity = now
                request.user.save(update_fields=['last_activity'])

        response = self.get_response(request)
        return response
