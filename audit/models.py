import uuid
from django.db import models


class AuditLog(models.Model):
    class Action(models.TextChoices):
        VIEW = 'VIEW', 'View'
        UPDATE = 'UPDATE', 'Update'
        CREATE = 'CREATE', 'Create'
        DELETE = 'DELETE', 'Delete'
        LOGIN = 'LOGIN', 'Login'
        QUEUE = 'QUEUE', 'Queue'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=16, choices=Action.choices)
    resource_type = models.CharField(max_length=64)
    resource_id = models.CharField(max_length=64, null=True, blank=True)
    patient = models.ForeignKey('patients.Patient', on_delete=models.SET_NULL, null=True, blank=True)
    visit = models.ForeignKey('clinic.Visit', on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['action', 'resource_type']),
            models.Index(fields=['patient']),
            models.Index(fields=['visit']),
            models.Index(fields=['created_at']),
        ]