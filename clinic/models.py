import uuid
from django.db import models
from django.utils import timezone


class Department(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128)
    description = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class DoctorProfile(models.Model):
    class Availability(models.TextChoices):
        AVAILABLE = 'Available', 'Available'
        IN_CONSULTATION = 'In Consultation', 'In Consultation'
        ON_BREAK = 'On Break', 'On Break'
        OFFLINE = 'Offline', 'Offline'

    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE)
    specialization = models.CharField(max_length=128, null=True, blank=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    availability_status = models.CharField(max_length=32, choices=Availability.choices, default=Availability.AVAILABLE)


class QueueCounter(models.Model):
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE)
    date = models.DateField()
    current_number = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('doctor', 'date')


class QueueEntry(models.Model):
    class Status(models.TextChoices):
        WAITING_DOCTOR_ASSIGNMENT = 'WaitingDoctorAssignment', 'Waiting Doctor Assignment'
        WAITING_NURSE = 'WaitingNurse', 'Waiting Nurse'
        READY_FOR_DOCTOR = 'ReadyForDoctor', 'Ready For Doctor'
        IN_CONSULTATION = 'InConsultation', 'In Consultation'
        DONE = 'Done', 'Done'
        NO_SHOW = 'NoShow', 'No Show'
        SKIPPED = 'Skipped', 'Skipped'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey('patients.Patient', on_delete=models.CASCADE)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.SET_NULL, null=True, blank=True)
    queue_number = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.WAITING_DOCTOR_ASSIGNMENT)
    assigned_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_queue_entries')
    nurse = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='nurse_queue_entries')
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['doctor', 'status']),
            models.Index(fields=['created_at']),
        ]


class Vitals(models.Model):
    class TriageLevel(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'
        CRITICAL = 'critical', 'Critical'

    queue_entry = models.OneToOneField(QueueEntry, on_delete=models.CASCADE)
    bp_systolic = models.IntegerField(null=True, blank=True)
    bp_diastolic = models.IntegerField(null=True, blank=True)
    temp_c = models.FloatField(null=True, blank=True)
    weight_kg = models.FloatField(null=True, blank=True)
    height_cm = models.FloatField(null=True, blank=True)
    pulse = models.IntegerField(null=True, blank=True)
    resp_rate = models.IntegerField(null=True, blank=True)
    spo2 = models.FloatField(null=True, blank=True)
    triage_level = models.CharField(max_length=16, choices=TriageLevel.choices)
    nursing_notes = models.TextField(null=True, blank=True)
    nurse = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)


class Visit(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        FINAL = 'final', 'Final'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    queue_entry = models.OneToOneField(QueueEntry, on_delete=models.CASCADE)
    patient = models.ForeignKey('patients.Patient', on_delete=models.CASCADE)
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE)
    complaint = models.TextField(null=True, blank=True)
    diagnosis = models.TextField(null=True, blank=True)
    doctor_notes = models.TextField(null=True, blank=True)
    prescription_text = models.TextField(null=True, blank=True)
    lab_request = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    finalized_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['patient', 'created_at']),
            models.Index(fields=['doctor', 'created_at']),
        ]