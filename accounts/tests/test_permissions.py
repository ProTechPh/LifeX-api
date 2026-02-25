"""
Comprehensive tests for accounts app permissions
"""
import pytest
from rest_framework.test import APIRequestFactory
from accounts.models import User
from accounts.permissions import IsITAdmin, IsRole


@pytest.mark.unit
@pytest.mark.django_db
class TestIsITAdminPermission:
    """Test IsITAdmin permission class"""
    
    def setup_method(self):
        """Setup test request factory"""
        self.factory = APIRequestFactory()
        self.permission = IsITAdmin()
    
    def test_it_admin_has_permission(self, it_admin_user):
        """Test IT admin has permission"""
        request = self.factory.get('/')
        request.user = it_admin_user
        
        assert self.permission.has_permission(request, None) is True
    
    def test_non_admin_no_permission(self, patient_user):
        """Test non-admin user doesn't have permission"""
        request = self.factory.get('/')
        request.user = patient_user
        
        assert self.permission.has_permission(request, None) is False
    
    def test_doctor_no_permission(self, doctor_user):
        """Test doctor doesn't have permission"""
        request = self.factory.get('/')
        request.user = doctor_user
        
        assert self.permission.has_permission(request, None) is False
    
    def test_nurse_no_permission(self, nurse_user):
        """Test nurse doesn't have permission"""
        request = self.factory.get('/')
        request.user = nurse_user
        
        assert self.permission.has_permission(request, None) is False
    
    def test_receptionist_no_permission(self, receptionist_user):
        """Test receptionist doesn't have permission"""
        request = self.factory.get('/')
        request.user = receptionist_user
        
        assert self.permission.has_permission(request, None) is False
    
    def test_unauthenticated_no_permission(self):
        """Test unauthenticated user doesn't have permission"""
        from django.contrib.auth.models import AnonymousUser
        request = self.factory.get('/')
        request.user = AnonymousUser()
        
        assert self.permission.has_permission(request, None) is False


@pytest.mark.unit
@pytest.mark.django_db
class TestIsRolePermission:
    """Test IsRole permission class"""
    
    def setup_method(self):
        """Setup test request factory"""
        self.factory = APIRequestFactory()
    
    def test_matching_role_has_permission(self, doctor_user):
        """Test user with matching role has permission"""
        permission = IsRole()
        
        # Mock view with allowed_roles
        class MockView:
            allowed_roles = [User.Role.DOCTOR]
        
        request = self.factory.get('/')
        request.user = doctor_user
        view = MockView()
        
        assert permission.has_permission(request, view) is True
    
    def test_non_matching_role_no_permission(self, patient_user):
        """Test user with non-matching role doesn't have permission"""
        permission = IsRole()
        
        class MockView:
            allowed_roles = [User.Role.DOCTOR]
        
        request = self.factory.get('/')
        request.user = patient_user
        view = MockView()
        
        assert permission.has_permission(request, view) is False
    
    def test_multiple_allowed_roles(self, receptionist_user):
        """Test permission with multiple allowed roles"""
        permission = IsRole()
        
        class MockView:
            allowed_roles = [User.Role.RECEPTIONIST, User.Role.IT_ADMIN]
        
        request = self.factory.get('/')
        request.user = receptionist_user
        view = MockView()
        
        assert permission.has_permission(request, view) is True
    
    def test_it_admin_needs_to_be_in_allowed_roles(self, it_admin_user):
        """Test IT admin must be in allowed_roles list (IsRole doesn't give IT admins special treatment)"""
        permission = IsRole()
        
        class MockView:
            allowed_roles = [User.Role.DOCTOR]
        
        request = self.factory.get('/')
        request.user = it_admin_user
        view = MockView()
        
        # IsRole doesn't give IT admins special treatment - they must be in allowed_roles
        assert permission.has_permission(request, view) is False
    
    def test_unauthenticated_no_permission(self):
        """Test unauthenticated user doesn't have permission"""
        from django.contrib.auth.models import AnonymousUser
        permission = IsRole()
        
        class MockView:
            allowed_roles = [User.Role.DOCTOR]
        
        request = self.factory.get('/')
        request.user = AnonymousUser()
        view = MockView()
        
        assert permission.has_permission(request, view) is False
    
    def test_no_allowed_roles_defined(self, doctor_user):
        """Test when view has no allowed_roles defined"""
        permission = IsRole()
        
        class MockView:
            pass
        
        request = self.factory.get('/')
        request.user = doctor_user
        view = MockView()
        
        # Should default to False when no allowed_roles
        assert permission.has_permission(request, view) is False
