from django.contrib import admin
from .models import Patient, FaceEnrollment


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'birthdate', 'phone', 'didit_verified', 'didit_status')
    search_fields = ('full_name', 'phone', 'email')


@admin.register(FaceEnrollment)
class FaceEnrollmentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'embedding_version', 'enrolled_at', 'failed_attempts', 'locked_until')