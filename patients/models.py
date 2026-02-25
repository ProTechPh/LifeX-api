import uuid
from django.db import models
from encrypted_model_fields.fields import EncryptedCharField, EncryptedTextField


class Patient(models.Model):
    class DiditStatus(models.TextChoices):
        NOT_STARTED = 'Not Started', 'Not Started'
        APPROVED = 'Approved', 'Approved'
        DECLINED = 'Declined', 'Declined'
        IN_REVIEW = 'In Review', 'In Review'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    full_name = models.CharField(max_length=255)
    birthdate = models.DateField()
    phone = models.CharField(max_length=32, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    sex = models.CharField(max_length=16, null=True, blank=True)
    eye_color = models.CharField(max_length=32, null=True, blank=True)
    allergies = models.TextField(null=True, blank=True)

    # Extended Demographics
    middle_name = models.CharField(max_length=128, null=True, blank=True)
    suffix = models.CharField(max_length=32, null=True, blank=True)
    birthplace = models.CharField(max_length=255, null=True, blank=True)
    zip_code = models.CharField(max_length=16, null=True, blank=True)
    civil_status = models.CharField(max_length=32, null=True, blank=True)
    nationality = models.CharField(max_length=64, null=True, blank=True)

    # Emergency Contact
    emergency_contact_name = models.CharField(max_length=255, null=True, blank=True)
    emergency_contact_phone = models.CharField(max_length=32, null=True, blank=True)

    # Secure
    ssn = EncryptedCharField(max_length=32, null=True, blank=True)

    weight = models.CharField(max_length=16, null=True, blank=True)  # Store as string to keep unit flexibility or parse later
    height = models.CharField(max_length=16, null=True, blank=True)
    religion = models.CharField(max_length=64, null=True, blank=True)

    didit_verified = models.BooleanField(default=False)
    didit_status = models.CharField(max_length=16, choices=DiditStatus.choices, default=DiditStatus.NOT_STARTED)
    didit_session_id = models.CharField(max_length=64, null=True, blank=True)
    didit_session_number = models.CharField(max_length=32, null=True, blank=True)
    didit_verified_at = models.DateTimeField(null=True, blank=True)

    didit_id_number = EncryptedCharField(max_length=128, null=True, blank=True)
    didit_extracted_first_name = models.CharField(max_length=128, null=True, blank=True)
    didit_extracted_last_name = models.CharField(max_length=128, null=True, blank=True)
    didit_extracted_dob = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['full_name']),
            models.Index(fields=['birthdate']),
        ]

    def __str__(self):
        return self.full_name


class FaceEnrollment(models.Model):
    patient = models.OneToOneField(Patient, on_delete=models.CASCADE)
    embedding_encrypted = EncryptedTextField(null=True, blank=True)
    embedding_version = models.CharField(max_length=32, default='insightface-v1')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    last_match_score = models.FloatField(null=True, blank=True)
    failed_attempts = models.PositiveIntegerField(default=0)
    failed_window_start = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True)

    def is_locked(self, now):
        return self.locked_until is not None and self.locked_until > now


class IDScanLoginSession(models.Model):
    """Track ID scan login sessions to prevent replay attacks"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_id = models.CharField(max_length=64, unique=True, db_index=True)
    session_token = models.CharField(max_length=128, null=True, blank=True)
    patient = models.ForeignKey(Patient, on_delete=models.SET_NULL, null=True, blank=True)
    used_for_login = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=['session_id']),
            models.Index(fields=['created_at']),
            models.Index(fields=['used_for_login']),
        ]

    def __str__(self):
        return f"IDScanSession {self.session_id[:8]}... ({'used' if self.used_for_login else 'unused'})"
