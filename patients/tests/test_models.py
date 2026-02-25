"""
Comprehensive tests for patients app models
"""
import pytest
from datetime import datetime, timedelta
from django.utils import timezone
from patients.models import Patient, FaceEnrollment


@pytest.mark.unit
@pytest.mark.django_db
class TestPatientModel:
    """Test Patient model"""
    
    def test_create_patient(self, user_factory):
        """Test creating a patient"""
        user = user_factory()
        patient = Patient.objects.create(
            user=user,
            full_name='John Doe',
            birthdate='1990-01-01',
            phone='1234567890',
            email='john@example.com',
            address='123 Main St'
        )
        
        assert patient.user == user
        assert patient.full_name == 'John Doe'
        assert str(patient.birthdate) == '1990-01-01'
        assert patient.phone == '1234567890'
        assert patient.email == 'john@example.com'
        assert patient.address == '123 Main St'
    
    def test_patient_str_representation(self):
        """Test patient string representation"""
        patient = Patient.objects.create(
            full_name='Jane Smith',
            birthdate='1985-05-15'
        )
        
        assert str(patient) == 'Jane Smith'
    
    def test_patient_has_uuid_primary_key(self):
        """Test patient has UUID as primary key"""
        patient = Patient.objects.create(
            full_name='Test Patient',
            birthdate='1990-01-01'
        )
        
        assert len(str(patient.id)) == 36  # UUID string length
    
    def test_patient_didit_status_choices(self):
        """Test patient didit status choices"""
        assert Patient.DiditStatus.NOT_STARTED == 'Not Started'
        assert Patient.DiditStatus.APPROVED == 'Approved'
        assert Patient.DiditStatus.DECLINED == 'Declined'
        assert Patient.DiditStatus.IN_REVIEW == 'In Review'
    
    def test_patient_default_didit_status(self):
        """Test patient default didit status"""
        patient = Patient.objects.create(
            full_name='Test Patient',
            birthdate='1990-01-01'
        )
        
        assert patient.didit_status == Patient.DiditStatus.NOT_STARTED
        assert patient.didit_verified is False
    
    def test_patient_with_didit_verification(self):
        """Test patient with didit verification"""
        patient = Patient.objects.create(
            full_name='Verified Patient',
            birthdate='1990-01-01',
            didit_verified=True,
            didit_status=Patient.DiditStatus.APPROVED,
            didit_session_id='session123',
            didit_verified_at=timezone.now()
        )
        
        assert patient.didit_verified is True
        assert patient.didit_status == Patient.DiditStatus.APPROVED
        assert patient.didit_session_id == 'session123'
        assert patient.didit_verified_at is not None
    
    def test_patient_without_user(self):
        """Test patient can exist without user account"""
        patient = Patient.objects.create(
            full_name='No User Patient',
            birthdate='1990-01-01'
        )
        
        assert patient.user is None
    
    def test_patient_optional_fields(self):
        """Test patient with only required fields"""
        patient = Patient.objects.create(
            full_name='Minimal Patient',
            birthdate='1990-01-01'
        )
        
        assert patient.phone is None
        assert patient.email is None
        assert patient.address is None
    
    def test_patient_created_at_auto_set(self):
        """Test patient created_at is automatically set"""
        patient = Patient.objects.create(
            full_name='Test Patient',
            birthdate='1990-01-01'
        )
        
        assert patient.created_at is not None


@pytest.mark.unit
@pytest.mark.django_db
class TestFaceEnrollmentModel:
    """Test FaceEnrollment model"""
    
    def test_create_face_enrollment(self, patient_factory):
        """Test creating a face enrollment"""
        patient = patient_factory()
        enrollment = FaceEnrollment.objects.create(
            patient=patient,
            embedding_encrypted='encrypted_data'
        )
        
        assert enrollment.patient == patient
        assert enrollment.embedding_encrypted == 'encrypted_data'
        assert enrollment.embedding_version == 'insightface-v1'
        assert enrollment.failed_attempts == 0
    
    def test_face_enrollment_default_values(self, patient_factory):
        """Test face enrollment default values"""
        patient = patient_factory()
        enrollment = FaceEnrollment.objects.create(patient=patient)
        
        assert enrollment.embedding_version == 'insightface-v1'
        assert enrollment.failed_attempts == 0
        assert enrollment.last_match_score is None
        assert enrollment.failed_window_start is None
        assert enrollment.locked_until is None
    
    def test_face_enrollment_is_locked_when_locked(self, patient_factory):
        """Test is_locked returns True when locked"""
        patient = patient_factory()
        future_time = timezone.now() + timedelta(hours=1)
        enrollment = FaceEnrollment.objects.create(
            patient=patient,
            locked_until=future_time
        )
        
        assert enrollment.is_locked(timezone.now()) is True
    
    def test_face_enrollment_is_not_locked_when_expired(self, patient_factory):
        """Test is_locked returns False when lock expired"""
        patient = patient_factory()
        past_time = timezone.now() - timedelta(hours=1)
        enrollment = FaceEnrollment.objects.create(
            patient=patient,
            locked_until=past_time
        )
        
        assert enrollment.is_locked(timezone.now()) is False
    
    def test_face_enrollment_is_not_locked_when_no_lock(self, patient_factory):
        """Test is_locked returns False when no lock set"""
        patient = patient_factory()
        enrollment = FaceEnrollment.objects.create(patient=patient)
        
        assert enrollment.is_locked(timezone.now()) is False
    
    def test_face_enrollment_one_to_one_with_patient(self, patient_factory):
        """Test face enrollment is one-to-one with patient"""
        patient = patient_factory()
        enrollment1 = FaceEnrollment.objects.create(patient=patient)
        
        # Trying to create another enrollment for same patient should fail
        with pytest.raises(Exception):  # IntegrityError
            FaceEnrollment.objects.create(patient=patient)
    
    def test_face_enrollment_tracks_failed_attempts(self, patient_factory):
        """Test face enrollment tracks failed attempts"""
        patient = patient_factory()
        enrollment = FaceEnrollment.objects.create(
            patient=patient,
            failed_attempts=3,
            failed_window_start=timezone.now()
        )
        
        assert enrollment.failed_attempts == 3
        assert enrollment.failed_window_start is not None
    
    def test_face_enrollment_tracks_match_score(self, patient_factory):
        """Test face enrollment tracks last match score"""
        patient = patient_factory()
        enrollment = FaceEnrollment.objects.create(
            patient=patient,
            last_match_score=0.95
        )
        
        assert enrollment.last_match_score == 0.95
    
    def test_face_enrollment_enrolled_at_auto_set(self, patient_factory):
        """Test enrolled_at is automatically set"""
        patient = patient_factory()
        enrollment = FaceEnrollment.objects.create(patient=patient)
        
        assert enrollment.enrolled_at is not None
