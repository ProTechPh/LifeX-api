from django.db import transaction
from django.utils import timezone

from clinic.models import QueueCounter


def allocate_queue_number(doctor):
    today = timezone.now().date()
    with transaction.atomic():
        counter, _ = QueueCounter.objects.select_for_update().get_or_create(
            doctor=doctor,
            date=today,
            defaults={'current_number': 0},
        )
        counter.current_number += 1
        counter.save(update_fields=['current_number'])
        return counter.current_number


def allocate_department_queue_number(department):
    """Allocate a sequential queue number for a department (before doctor assignment)"""
    from clinic.models import QueueEntry
    today = timezone.now().date()
    # Count existing queue entries for this department today
    count = QueueEntry.objects.filter(
        department=department,
        created_at__date=today
    ).count()
    return count + 1