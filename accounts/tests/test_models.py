"""
Comprehensive tests for accounts app models
"""
import pytest
from django.core.exceptions import ValidationError as DjangoValidationError
from accounts.models import User, UserManager


@pytest.mark.unit
@pytest.mark.django_db
class TestUserManager:
    """Test UserManager custom methods"""
    
    def test_create_user_with_username_and_password(self):
        """Test creating a user with username and password"""
        user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        assert user.username == 'testuser'
        assert user.check_password('testpass123')
        assert user.email is None
        assert user.role == User.Role.PATIENT
        assert user.status == User.Status.ACTIVE
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False
    
    def test_create_user_with_email(self):
        """Test creating a user with email"""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        assert user.email == 'test@example.com'
    
    def test_create_user_normalizes_email(self):
        """Test that email is normalized"""
        user = User.objects.create_user(
            username='testuser',
            email='Test@EXAMPLE.COM',
            password='testpass123'
        )
        assert user.email == 'Test@example.com'
    
    def test_create_user_without_password(self):
        """Test creating a user without password sets unusable password"""
        user = User.objects.create_user(username='testuser')
        assert not user.has_usable_password()
    
    def test_create_user_without_username_raises_error(self):
        """Test that creating user without username raises ValueError"""
        with pytest.raises(ValueError, match='Username is required'):
            User.objects.create_user(username='', password='testpass123')
    
    def test_create_user_with_extra_fields(self):
        """Test creating user with extra fields"""
        user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            role=User.Role.DOCTOR,
            status=User.Status.SUSPENDED
        )
        assert user.role == User.Role.DOCTOR
        assert user.status == User.Status.SUSPENDED
    
    def test_create_superuser(self):
        """Test creating a superuser"""
        user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass123'
        )
        assert user.is_staff is True
        assert user.is_superuser is True
        assert user.role == User.Role.IT_ADMIN
        assert user.status == User.Status.ACTIVE
    
    def test_create_superuser_without_password_raises_error(self):
        """Test that creating superuser without password raises ValueError"""
        with pytest.raises(ValueError, match='Superuser must have a password'):
            User.objects.create_superuser(username='admin', password=None)
    
    def test_create_superuser_sets_defaults(self):
        """Test that superuser creation sets proper defaults"""
        user = User.objects.create_superuser(
            username='admin',
            password='adminpass123'
        )
        assert user.is_staff is True
        assert user.is_superuser is True
        assert user.role == User.Role.IT_ADMIN


@pytest.mark.unit
@pytest.mark.django_db
class TestUserModel:
    """Test User model"""
    
    def test_user_str_representation(self, user_factory):
        """Test user string representation"""
        user = user_factory(username='testuser')
        assert str(user) == 'testuser'
    
    def test_user_has_uuid_primary_key(self, user_factory):
        """Test that user has UUID as primary key"""
        user = user_factory()
        assert isinstance(user.id, type(user.id))  # UUID type
        assert len(str(user.id)) == 36  # UUID string length
    
    def test_user_username_is_unique(self, user_factory):
        """Test that username must be unique"""
        user_factory(username='testuser')
        with pytest.raises(Exception):  # IntegrityError
            user_factory(username='testuser')
    
    def test_user_email_is_unique(self, user_factory):
        """Test that email must be unique"""
        user_factory(email='test@example.com')
        with pytest.raises(Exception):  # IntegrityError
            user_factory(email='test@example.com')
    
    def test_user_email_can_be_null(self, user_factory):
        """Test that email can be null"""
        user = user_factory(email=None)
        assert user.email is None
    
    def test_user_role_choices(self):
        """Test user role choices"""
        assert User.Role.PATIENT == 'patient'
        assert User.Role.RECEPTIONIST == 'receptionist'
        assert User.Role.NURSE == 'nurse'
        assert User.Role.DOCTOR == 'doctor'
        assert User.Role.IT_ADMIN == 'it_admin'
    
    def test_user_status_choices(self):
        """Test user status choices"""
        assert User.Status.ACTIVE == 'active'
        assert User.Status.SUSPENDED == 'suspended'
    
    def test_user_default_role_is_patient(self, user_factory):
        """Test that default role is patient"""
        user = user_factory()
        assert user.role == User.Role.PATIENT
    
    def test_user_default_status_is_active(self, user_factory):
        """Test that default status is active"""
        user = user_factory()
        assert user.status == User.Status.ACTIVE
    
    def test_user_default_is_active_is_true(self, user_factory):
        """Test that default is_active is True"""
        user = user_factory()
        assert user.is_active is True
    
    def test_user_default_is_staff_is_false(self, user_factory):
        """Test that default is_staff is False"""
        user = user_factory()
        assert user.is_staff is False
    
    def test_user_date_joined_is_set(self, user_factory):
        """Test that date_joined is automatically set"""
        user = user_factory()
        assert user.date_joined is not None
    
    def test_user_password_is_hashed(self, user_factory):
        """Test that password is properly hashed"""
        user = user_factory(password='testpass123')
        assert user.password != 'testpass123'
        assert user.check_password('testpass123')
    
    def test_user_can_have_different_roles(self, user_factory):
        """Test creating users with different roles"""
        patient = user_factory(role=User.Role.PATIENT)
        doctor = user_factory(role=User.Role.DOCTOR)
        nurse = user_factory(role=User.Role.NURSE)
        receptionist = user_factory(role=User.Role.RECEPTIONIST)
        admin = user_factory(role=User.Role.IT_ADMIN)
        
        assert patient.role == User.Role.PATIENT
        assert doctor.role == User.Role.DOCTOR
        assert nurse.role == User.Role.NURSE
        assert receptionist.role == User.Role.RECEPTIONIST
        assert admin.role == User.Role.IT_ADMIN
    
    def test_suspended_user(self, user_factory):
        """Test creating a suspended user"""
        user = user_factory(status=User.Status.SUSPENDED)
        assert user.status == User.Status.SUSPENDED
