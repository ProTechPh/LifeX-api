"""
Comprehensive tests for clinic app models
"""
import pytest
from django.utils import timezone
from datetime import date
from clinic.models import DoctorProfile, QueueCounter, QueueEntry, Vitals, Visit


@pytest.mark.unit
@pytest.mark.django_db
class TestDoctorProfileModel:
    """Test DoctorProfile model"""
    
    def test_create_doctor_profile(self, doctor_user):
        """Test creating a doctor profile"""
        profile = DoctorProfile.objects.create(
            user=doctor_user,
            specialization='Cardiology'
        )
        
        assert profile.user == doctor_user
        assert profile.specialization == 'Cardiology'
        assert profile.availability_status == DoctorProfile.Availability.AVAILABLE
    
    def test_doctor_profile_availability_choices(self):
        """Test doctor profile availability choices"""
        assert DoctorProfile.Availability.AVAILABLE == 'Available'
        assert DoctorProfile.Availability.IN_CONSULTATION == 'In Consultation'
        assert DoctorProfile.Availability.ON_BREAK == 'On Break'
        assert DoctorProfile.Availability.OFFLINE == 'Offline'
    
    def test_doctor_profile_default_availability(self, doctor_user):
        """Test default availability status"""
        profile = DoctorProfile.objects.create(user=doctor_user)
        assert profile.availability_status == DoctorProfile.Availability.AVAILABLE


@pytest.mark.unit
@pytest.mark.django_db
class TestQueueCounterModel:
    """Test QueueCounter model"""
    
    def test_create_queue_counter(self, doctor_user):
        """Test creating a queue counter"""
        profile = DoctorProfile.objects.create(user=doctor_user)
        today = date.today()
        counter = QueueCounter.objects.create(
            doctor=profile,
            date=today,
            current_number=5
        )
        
        assert counter.doctor == profile
        assert counter.date == today
        assert counter.current_number == 5
    
    def test_queue_counter_unique_together(self, doctor_user):
        """Test queue counter unique constraint"""
        profile = DoctorProfile.objects.create(user=doctor_user)
        today = date.today()
        QueueCounter.objects.create(doctor=profile, date=today)
        
        with pytest.raises(Exception):  # IntegrityError
            QueueCounter.objects.create(doctor=profile, date=today)


@pytest.mark.unit
@pytest.mark.django_db
class TestQueueEntryModel:
    """Test QueueEntry model"""
    
    def test_create_queue_entry(self, patient_factory, doctor_user):
        """Test creating a queue entry"""
        patient = patient_factory()
        profile = DoctorProfile.objects.create(user=doctor_user)
        
        entry = QueueEntry.objects.create(
            patient=patient,
            doctor=profile,
            queue_number=1,
            status=QueueEntry.Status.WAITING_NURSE
        )
        
        assert entry.patient == patient
        assert entry.doctor == profile
        assert entry.queue_number == 1
        assert entry.status == QueueEntry.Status.WAITING_NURSE
    
    def test_queue_entry_status_choices(self):
        """Test queue entry status choices"""
        assert QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT == 'WaitingDoctorAssignment'
        assert QueueEntry.Status.WAITING_NURSE == 'WaitingNurse'
        assert QueueEntry.Status.READY_FOR_DOCTOR == 'ReadyForDoctor'
        assert QueueEntry.Status.IN_CONSULTATION == 'InConsultation'
        assert QueueEntry.Status.DONE == 'Done'
        assert QueueEntry.Status.NO_SHOW == 'NoShow'
        assert QueueEntry.Status.SKIPPED == 'Skipped'
    
    def test_queue_entry_default_status(self, patient_factory):
        """Test default queue entry status"""
        patient = patient_factory()
        entry = QueueEntry.objects.create(patient=patient)
        
        assert entry.status == QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT
    
    def test_queue_entry_timestamps(self, patient_factory):
        """Test queue entry timestamps"""
        patient = patient_factory()
        now = timezone.now()
        entry = QueueEntry.objects.create(
            patient=patient,
            started_at=now,
            finished_at=now
        )
        
        assert entry.created_at is not None
        assert entry.started_at == now
        assert entry.finished_at == now


@pytest.mark.unit
@pytest.mark.django_db
class TestVitalsModel:
    """Test Vitals model"""
    
    def test_create_vitals(self, patient_factory, nurse_user):
        """Test creating vitals record"""
        patient = patient_factory()
        entry = QueueEntry.objects.create(patient=patient)
        
        vitals = Vitals.objects.create(
            queue_entry=entry,
            bp_systolic=120,
            bp_diastolic=80,
            temp_c=37.0,
            weight_kg=70.0,
            height_cm=170.0,
            pulse=72,
            resp_rate=16,
            spo2=98.0,
            triage_level=Vitals.TriageLevel.LOW,
            nursing_notes='Patient stable',
            nurse=nurse_user
        )
        
        assert vitals.queue_entry == entry
        assert vitals.bp_systolic == 120
        assert vitals.bp_diastolic == 80
        assert vitals.temp_c == 37.0
        assert vitals.triage_level == Vitals.TriageLevel.LOW
    
    def test_vitals_triage_level_choices(self):
        """Test vitals triage level choices"""
        assert Vitals.TriageLevel.LOW == 'low'
        assert Vitals.TriageLevel.MEDIUM == 'medium'
        assert Vitals.TriageLevel.HIGH == 'high'
        assert Vitals.TriageLevel.CRITICAL == 'critical'
    
    def test_vitals_one_to_one_with_queue_entry(self, patient_factory):
        """Test vitals is one-to-one with queue entry"""
        patient = patient_factory()
        entry = QueueEntry.objects.create(patient=patient)
        Vitals.objects.create(
            queue_entry=entry,
            triage_level=Vitals.TriageLevel.LOW
        )
        
        with pytest.raises(Exception):  # IntegrityError
            Vitals.objects.create(
                queue_entry=entry,
                triage_level=Vitals.TriageLevel.MEDIUM
            )


@pytest.mark.unit
@pytest.mark.django_db
class TestVisitModel:
    """Test Visit model"""
    
    def test_create_visit(self, patient_factory, doctor_user):
        """Test creating a visit"""
        patient = patient_factory()
        profile = DoctorProfile.objects.create(user=doctor_user)
        entry = QueueEntry.objects.create(patient=patient, doctor=profile)
        
        visit = Visit.objects.create(
            queue_entry=entry,
            patient=patient,
            doctor=profile,
            complaint='Headache',
            diagnosis='Migraine',
            doctor_notes='Prescribed pain medication',
            prescription_text='Ibuprofen 400mg',
            lab_request='Blood test',
            status=Visit.Status.DRAFT
        )
        
        assert visit.queue_entry == entry
        assert visit.patient == patient
        assert visit.doctor == profile
        assert visit.complaint == 'Headache'
        assert visit.diagnosis == 'Migraine'
        assert visit.status == Visit.Status.DRAFT
    
    def test_visit_status_choices(self):
        """Test visit status choices"""
        assert Visit.Status.DRAFT == 'draft'
        assert Visit.Status.FINAL == 'final'
    
    def test_visit_default_status(self, patient_factory, doctor_user):
        """Test default visit status"""
        patient = patient_factory()
        profile = DoctorProfile.objects.create(user=doctor_user)
        entry = QueueEntry.objects.create(patient=patient, doctor=profile)
        
        visit = Visit.objects.create(
            queue_entry=entry,
            patient=patient,
            doctor=profile
        )
        
        assert visit.status == Visit.Status.DRAFT
    
    def test_visit_finalized_at(self, patient_factory, doctor_user):
        """Test visit finalized_at timestamp"""
        patient = patient_factory()
        profile = DoctorProfile.objects.create(user=doctor_user)
        entry = QueueEntry.objects.create(patient=patient, doctor=profile)
        now = timezone.now()
        
        visit = Visit.objects.create(
            queue_entry=entry,
            patient=patient,
            doctor=profile,
            status=Visit.Status.FINAL,
            finalized_at=now
        )
        
        assert visit.finalized_at == now
    
    def test_visit_one_to_one_with_queue_entry(self, patient_factory, doctor_user):
        """Test visit is one-to-one with queue entry"""
        patient = patient_factory()
        profile = DoctorProfile.objects.create(user=doctor_user)
        entry = QueueEntry.objects.create(patient=patient, doctor=profile)
        
        Visit.objects.create(
            queue_entry=entry,
            patient=patient,
            doctor=profile
        )
        
        with pytest.raises(Exception):  # IntegrityError
            Visit.objects.create(
                queue_entry=entry,
                patient=patient,
                doctor=profile
            )
