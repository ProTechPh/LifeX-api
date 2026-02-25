"""
Root conftest.py for pytest fixtures shared across all test modules
"""
import pytest
from django.conf import settings
from rest_framework.test import APIClient
from accounts.models import User
from patients.models import Patient
import uuid


@pytest.fixture
def api_client():
    """Return an API client for making requests"""
    return APIClient()


@pytest.fixture
def user_factory(db):
    """Factory for creating users with different roles"""
    def create_user(
        username=None,
        email='__default__',
        password='testpass123',
        role=User.Role.PATIENT,
        status=User.Status.ACTIVE,
        **kwargs
    ):
        if username is None:
            username = f'user_{uuid.uuid4().hex[:8]}'
        if email == '__default__':
            email = f'{username}@example.com'
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            status=status,
            **kwargs
        )
        return user
    return create_user


@pytest.fixture
def patient_user(user_factory):
    """Create a patient user"""
    return user_factory(role=User.Role.PATIENT)


@pytest.fixture
def receptionist_user(user_factory):
    """Create a receptionist user"""
    return user_factory(role=User.Role.RECEPTIONIST)


@pytest.fixture
def nurse_user(user_factory):
    """Create a nurse user"""
    return user_factory(role=User.Role.NURSE)


@pytest.fixture
def doctor_user(user_factory):
    """Create a doctor user"""
    return user_factory(role=User.Role.DOCTOR)


@pytest.fixture
def it_admin_user(user_factory):
    """Create an IT admin user"""
    return user_factory(role=User.Role.IT_ADMIN, is_staff=True)


@pytest.fixture
def patient_factory(db, user_factory):
    """Factory for creating patients"""
    def create_patient(user=None, **kwargs):
        if user is None:
            user = user_factory(role=User.Role.PATIENT)
        
        defaults = {
            'full_name': 'John Doe',
            'birthdate': '1990-01-01',
        }
        defaults.update(kwargs)
        
        patient = Patient.objects.create(user=user, **defaults)
        return patient
    return create_patient


@pytest.fixture
def patient(patient_factory):
    """Create a single patient"""
    return patient_factory()


@pytest.fixture
def authenticated_client(api_client, patient_user):
    """Return an authenticated API client"""
    api_client.force_authenticate(user=patient_user)
    return api_client


@pytest.fixture
def admin_client(api_client, it_admin_user):
    """Return an authenticated admin API client"""
    api_client.force_authenticate(user=it_admin_user)
    return api_client


@pytest.fixture
def doctor_client(api_client, doctor_user):
    """Return an authenticated doctor API client"""
    api_client.force_authenticate(user=doctor_user)
    return api_client


@pytest.fixture
def nurse_client(api_client, nurse_user):
    """Return an authenticated nurse API client"""
    api_client.force_authenticate(user=nurse_user)
    return api_client


@pytest.fixture
def receptionist_client(api_client, receptionist_user):
    """Return an authenticated receptionist API client"""
    api_client.force_authenticate(user=receptionist_user)
    return api_client


@pytest.fixture(autouse=True)
def setup_test_settings(settings):
    """Configure settings for testing"""
    settings.FACE_CHALLENGE_EXP_SECONDS = 300
    settings.FACE_MATCH_THRESHOLD = 0.6
    settings.FACE_FAILED_WINDOW_MINUTES = 30
    settings.FACE_MAX_FAILED_ATTEMPTS = 5
    settings.FACE_LOCKOUT_MINUTES = 60
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    return settings
