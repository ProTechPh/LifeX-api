"""
Comprehensive tests for accounts app serializers
"""
import pytest
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from rest_framework.exceptions import ValidationError
from accounts.models import User
from accounts.serializers import (
    LoginSerializer, FaceLoginSerializer, SetPasswordSerializer,
    SendSetPasswordSerializer, UserSerializer, RoleUpdateSerializer
)


@pytest.mark.unit
@pytest.mark.django_db
class TestLoginSerializer:
    """Test LoginSerializer"""
    
    def test_valid_login_with_username(self, user_factory):
        """Test login with valid username"""
        user = user_factory(username='testuser', password='testpass123')
        serializer = LoginSerializer(data={
            'username_or_email': 'testuser',
            'password': 'testpass123'
        })
        
        assert serializer.is_valid()
        assert serializer.validated_data['user'] == user
    
    def test_valid_login_with_email(self, user_factory):
        """Test login with valid email"""
        user = user_factory(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        serializer = LoginSerializer(data={
            'username_or_email': 'test@example.com',
            'password': 'testpass123'
        })
        
        assert serializer.is_valid()
        assert serializer.validated_data['user'] == user
    
    def test_invalid_password(self, user_factory):
        """Test login with invalid password"""
        user = user_factory(username='testuser', password='testpass123')
        serializer = LoginSerializer(data={
            'username_or_email': 'testuser',
            'password': 'wrongpass'
        })
        
        assert not serializer.is_valid()
        assert 'non_field_errors' in serializer.errors
    
    def test_nonexistent_user(self):
        """Test login with non-existent user"""
        serializer = LoginSerializer(data={
            'username_or_email': 'nonexistent',
            'password': 'testpass123'
        })
        
        assert not serializer.is_valid()
    
    def test_suspended_user(self, user_factory):
        """Test login with suspended user"""
        user = user_factory(
            username='testuser',
            password='testpass123',
            status=User.Status.SUSPENDED
        )
        serializer = LoginSerializer(data={
            'username_or_email': 'testuser',
            'password': 'testpass123'
        })
        
        assert not serializer.is_valid()
        assert 'non_field_errors' in serializer.errors
    
    def test_inactive_user(self, user_factory):
        """Test login with inactive user"""
        user = user_factory(
            username='testuser',
            password='testpass123',
            is_active=False
        )
        serializer = LoginSerializer(data={
            'username_or_email': 'testuser',
            'password': 'testpass123'
        })
        
        assert not serializer.is_valid()


@pytest.mark.unit
class TestFaceLoginSerializer:
    """Test FaceLoginSerializer"""
    
    def test_valid_face_login_data(self):
        """Test valid face login data"""
        serializer = FaceLoginSerializer(data={
            'frames': ['frame1', 'frame2', 'frame3'],
            'challenge_token': 'test_token'
        })
        
        assert serializer.is_valid()
    
    def test_insufficient_frames(self):
        """Test with less than 3 frames"""
        serializer = FaceLoginSerializer(data={
            'frames': ['frame1', 'frame2'],
            'challenge_token': 'test_token'
        })
        
        assert not serializer.is_valid()
        assert 'frames' in serializer.errors
    
    def test_missing_challenge_token(self):
        """Test missing challenge token"""
        serializer = FaceLoginSerializer(data={
            'frames': ['frame1', 'frame2', 'frame3']
        })
        
        assert not serializer.is_valid()
        assert 'challenge_token' in serializer.errors


@pytest.mark.unit
@pytest.mark.django_db
class TestSetPasswordSerializer:
    """Test SetPasswordSerializer"""
    
    def test_valid_set_password(self, user_factory):
        """Test valid set password data"""
        user = user_factory()
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        serializer = SetPasswordSerializer(data={
            'uid': uid,
            'token': token,
            'new_password': 'newpass123'
        })
        
        assert serializer.is_valid()
        assert serializer.validated_data['user'] == user
    
    def test_invalid_token(self, user_factory):
        """Test with invalid token"""
        user = user_factory()
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        serializer = SetPasswordSerializer(data={
            'uid': uid,
            'token': 'invalid_token',
            'new_password': 'newpass123'
        })
        
        assert not serializer.is_valid()
    
    def test_invalid_uid(self):
        """Test with invalid UID"""
        serializer = SetPasswordSerializer(data={
            'uid': 'invalid_uid',
            'token': 'test_token',
            'new_password': 'newpass123'
        })
        
        assert not serializer.is_valid()


@pytest.mark.unit
class TestSendSetPasswordSerializer:
    """Test SendSetPasswordSerializer"""
    
    def test_valid_with_user_id(self):
        """Test valid data with user_id"""
        import uuid
        serializer = SendSetPasswordSerializer(data={
            'user_id': str(uuid.uuid4())
        })
        
        assert serializer.is_valid()
    
    def test_valid_with_email(self):
        """Test valid data with email"""
        serializer = SendSetPasswordSerializer(data={
            'email': 'test@example.com'
        })
        
        assert serializer.is_valid()
    
    def test_missing_both_fields(self):
        """Test with neither user_id nor email"""
        serializer = SendSetPasswordSerializer(data={})
        
        assert not serializer.is_valid()
        assert 'non_field_errors' in serializer.errors


@pytest.mark.unit
@pytest.mark.django_db
class TestUserSerializer:
    """Test UserSerializer"""
    
    def test_serialize_user(self, user_factory):
        """Test serializing a user"""
        user = user_factory(
            username='testuser',
            email='test@example.com',
            role=User.Role.DOCTOR
        )
        serializer = UserSerializer(user)
        
        assert serializer.data['username'] == 'testuser'
        assert serializer.data['email'] == 'test@example.com'
        assert serializer.data['role'] == User.Role.DOCTOR
        assert 'id' in serializer.data
        assert 'date_joined' in serializer.data
    
    def test_read_only_fields(self, user_factory):
        """Test that id and date_joined are read-only"""
        user = user_factory()
        import uuid
        new_id = uuid.uuid4()
        
        serializer = UserSerializer(user, data={
            'id': str(new_id),
            'username': 'newusername',
            'date_joined': '2020-01-01T00:00:00Z'
        }, partial=True)
        
        assert serializer.is_valid()
        serializer.save()
        user.refresh_from_db()
        
        # ID and date_joined should not change
        assert user.id != new_id
        assert user.username == 'newusername'


@pytest.mark.unit
@pytest.mark.django_db
class TestRoleUpdateSerializer:
    """Test RoleUpdateSerializer"""
    
    def test_update_role(self, user_factory):
        """Test updating user role"""
        user = user_factory(role=User.Role.PATIENT)
        serializer = RoleUpdateSerializer(user, data={
            'role': User.Role.DOCTOR
        }, partial=True)
        
        assert serializer.is_valid()
        serializer.save()
        user.refresh_from_db()
        assert user.role == User.Role.DOCTOR
    
    def test_update_status(self, user_factory):
        """Test updating user status"""
        user = user_factory(status=User.Status.ACTIVE)
        serializer = RoleUpdateSerializer(user, data={
            'status': User.Status.SUSPENDED
        }, partial=True)
        
        assert serializer.is_valid()
        serializer.save()
        user.refresh_from_db()
        assert user.status == User.Status.SUSPENDED
    
    def test_update_is_active(self, user_factory):
        """Test updating is_active"""
        user = user_factory(is_active=True)
        serializer = RoleUpdateSerializer(user, data={
            'is_active': False
        }, partial=True)
        
        assert serializer.is_valid()
        serializer.save()
        user.refresh_from_db()
        assert user.is_active is False
