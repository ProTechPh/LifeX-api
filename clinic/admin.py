from django.contrib import admin
from .models import DoctorProfile, QueueEntry, QueueCounter, Vitals, Visit


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'specialization', 'availability_status')


@admin.register(QueueEntry)
class QueueEntryAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'queue_number', 'status', 'created_at')
    list_filter = ('status',)


@admin.register(QueueCounter)
class QueueCounterAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'date', 'current_number')


@admin.register(Vitals)
class VitalsAdmin(admin.ModelAdmin):
    list_display = ('queue_entry', 'triage_level', 'recorded_at')


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'status', 'created_at')