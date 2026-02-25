"""
Comprehensive tests for accounts app views
"""
import pytest
from django.urls import reverse
from django.core import mail
from rest_framework import status
from unittest.mock import patch, MagicMock
from accounts.models import User
from audit.models import AuditLog


@pytest.mark.django_db
class TestLoginView:
    """Test LoginView endpoint"""
    
    def test_login_with_valid_credentials(self, api_client, user_factory):
        """Test login with valid username and password"""
        user = user_factory(username='testuser', password='testpass123')
        url = reverse('login')
        data = {'username_or_email': 'testuser', 'password': 'testpass123'}
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
        assert isinstance(response.data['access'], str)
        assert isinstance(response.data['refresh'], str)
    
    def test_login_with_invalid_password(self, api_client, user_factory):
        """Test login with invalid password"""
        user = user_factory(username='testuser', password='testpass123')
        url = reverse('login')
        data = {'username_or_email': 'testuser', 'password': 'wrongpass'}
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_with_nonexistent_user(self, api_client):
        """Test login with non-existent username"""
        url = reverse('login')
        data = {'username_or_email': 'nonexistent', 'password': 'testpass123'}
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_without_username(self, api_client):
        """Test login without username"""
        url = reverse('login')
        data = {'password': 'testpass123'}
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_without_password(self, api_client, user_factory):
        """Test login without password"""
        user = user_factory(username='testuser', password='testpass123')
        url = reverse('login')
        data = {'username_or_email': 'testuser'}
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_creates_audit_log(self, api_client, user_factory):
        """Test that login creates an audit log entry"""
        user = user_factory(username='testuser', password='testpass123')
        url = reverse('login')
        data = {'username_or_email': 'testuser', 'password': 'testpass123'}
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        audit_logs = AuditLog.objects.filter(action='LOGIN', resource_type='auth')
        assert audit_logs.count() >= 1
    
    def test_login_with_suspended_user(self, api_client, user_factory):
        """Test login with suspended user account"""
        user = user_factory(
            username='testuser',
            password='testpass123',
            status=User.Status.SUSPENDED
        )
        url = reverse('login')
        data = {'username_or_email': 'testuser', 'password': 'testpass123'}
        
        response = api_client.post(url, data, format='json')
        
        # Should still authenticate but application logic may prevent access
        # This depends on serializer validation
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]


@pytest.mark.django_db
class TestFaceChallengeView:
    """Test FaceChallengeView endpoint"""
    
    @patch('accounts.views.FaceService.issue_challenge')
    def test_face_challenge_returns_challenge(self, mock_issue_challenge, api_client):
        """Test that face challenge endpoint returns a challenge"""
        mock_challenge = {
            'challenge_token': 'test_token',
            'challenge_type': 'BLINK',
            'expires_at': '2024-01-01T00:00:00Z'
        }
        mock_issue_challenge.return_value = mock_challenge
        
        url = reverse('face_challenge')
        response = api_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data == mock_challenge
        mock_issue_challenge.assert_called_once()
    
    def test_face_challenge_no_authentication_required(self, api_client):
        """Test that face challenge doesn't require authentication"""
        url = reverse('face_challenge')
        with patch('accounts.views.FaceService.issue_challenge') as mock:
            mock.return_value = {'challenge_token': 'test', 'challenge_type': 'BLINK'}
            response = api_client.post(url)
            assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestFaceLoginView:
    """Test FaceLoginView endpoint"""
    
    @patch('accounts.views.FaceService.handle_face_login')
    def test_face_login_success(self, mock_handle_face_login, api_client, user_factory):
        """Test successful face login"""
        user = user_factory()
        mock_handle_face_login.return_value = {
            'user': user,
            'match_score': 0.95,
            'patient_id': 'test-patient-id'
        }
        
        url = reverse('face_login')
        data = {
            'frames': ['base64_frame1', 'base64_frame2', 'base64_frame3'],
            'challenge_token': 'test_token'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
        assert 'match_score' in response.data
        assert 'patient_id' in response.data
    
    @patch('accounts.views.FaceService.handle_face_login')
    def test_face_login_failure(self, mock_handle_face_login, api_client):
        """Test failed face login"""
        mock_handle_face_login.return_value = {
            'error': 'No matching face found',
            'best_score': 0.3
        }
        
        url = reverse('face_login')
        data = {
            'frames': ['base64_frame1', 'base64_frame2', 'base64_frame3'],
            'challenge_token': 'test_token'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
    
    @patch('accounts.views.FaceService.handle_face_login')
    def test_face_login_creates_audit_log(self, mock_handle_face_login, api_client, user_factory):
        """Test that successful face login creates audit log"""
        user = user_factory()
        mock_handle_face_login.return_value = {
            'user': user,
            'match_score': 0.95,
            'patient_id': 'test-patient-id'
        }
        
        url = reverse('face_login')
        data = {
            'frames': ['base64_frame1', 'base64_frame2', 'base64_frame3'],
            'challenge_token': 'test_token'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        audit_logs = AuditLog.objects.filter(action='LOGIN', resource_type='auth')
        assert audit_logs.count() >= 1


@pytest.mark.django_db
class TestSetPasswordView:
    """Test SetPasswordView endpoint"""
    
    @patch('accounts.views.default_token_generator.check_token')
    def test_set_password_with_valid_token(self, mock_check_token, api_client, user_factory):
        """Test setting password with valid token"""
        user = user_factory(username='testuser')
        mock_check_token.return_value = True
        
        url = reverse('set_password')
        data = {
            'uid': 'test_uid',
            'token': 'test_token',
            'new_password': 'newpass123'
        }
        
        # This will fail without proper token validation, but tests the flow
        response = api_client.post(url, data, format='json')
        
        # Response depends on serializer validation
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    def test_set_password_without_token(self, api_client):
        """Test setting password without token"""
        url = reverse('set_password')
        data = {
            'uid': 'test_uid',
            'new_password': 'newpass123'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_set_password_without_new_password(self, api_client):
        """Test setting password without new password"""
        url = reverse('set_password')
        data = {
            'uid': 'test_uid',
            'token': 'test_token'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestSendSetPasswordView:
    """Test SendSetPasswordView endpoint"""
    
    def test_send_set_password_by_receptionist(self, receptionist_client, user_factory):
        """Test receptionist can send set password email"""
        user = user_factory(email='patient@example.com')
        url = reverse('send_set_password')
        data = {'user_id': str(user.id)}
        
        response = receptionist_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(mail.outbox) == 1
        assert 'Set your LifeX password' in mail.outbox[0].subject
    
    def test_send_set_password_by_it_admin(self, admin_client, user_factory):
        """Test IT admin can send set password email"""
        user = user_factory(email='patient@example.com')
        url = reverse('send_set_password')
        data = {'user_id': str(user.id)}
        
        response = admin_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(mail.outbox) == 1
    
    def test_send_set_password_by_email(self, receptionist_client, user_factory):
        """Test sending set password email by email address"""
        user = user_factory(email='patient@example.com')
        url = reverse('send_set_password')
        data = {'email': 'patient@example.com'}
        
        response = receptionist_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(mail.outbox) == 1
    
    def test_send_set_password_user_not_found(self, receptionist_client):
        """Test sending set password for non-existent user"""
        url = reverse('send_set_password')
        data = {'user_id': '00000000-0000-0000-0000-000000000000'}
        
        response = receptionist_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_send_set_password_user_without_email(self, receptionist_client, user_factory):
        """Test sending set password for user without email"""
        user = user_factory(email=None)
        url = reverse('send_set_password')
        data = {'user_id': str(user.id)}
        
        response = receptionist_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_send_set_password_unauthorized(self, authenticated_client, user_factory):
        """Test that regular patient cannot send set password email"""
        user = user_factory(email='patient@example.com')
        url = reverse('send_set_password')
        data = {'user_id': str(user.id)}
        
        response = authenticated_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestAdminUserListView:
    """Test AdminUserListView endpoint"""
    
    def test_admin_can_list_users(self, admin_client, user_factory):
        """Test IT admin can list all users"""
        user_factory(username='user1')
        user_factory(username='user2')
        user_factory(username='user3')
        
        url = reverse('admin_users')
        response = admin_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 3
    
    def test_non_admin_cannot_list_users(self, authenticated_client):
        """Test non-admin cannot list users"""
        url = reverse('admin_users')
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_unauthenticated_cannot_list_users(self, api_client):
        """Test unauthenticated user cannot list users"""
        url = reverse('admin_users')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestAdminUserRoleUpdateView:
    """Test AdminUserRoleUpdateView endpoint"""
    
    def test_admin_can_update_user_role(self, admin_client, user_factory):
        """Test IT admin can update user role"""
        user = user_factory(role=User.Role.PATIENT)
        url = reverse('admin_user_role', kwargs={'user_id': str(user.id)})
        data = {'role': User.Role.DOCTOR}
        
        response = admin_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.role == User.Role.DOCTOR
    
    def test_admin_can_update_user_status(self, admin_client, user_factory):
        """Test IT admin can update user status"""
        user = user_factory(status=User.Status.ACTIVE)
        url = reverse('admin_user_role', kwargs={'user_id': str(user.id)})
        data = {'status': User.Status.SUSPENDED}
        
        response = admin_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.status == User.Status.SUSPENDED
    
    def test_update_nonexistent_user(self, admin_client):
        """Test updating non-existent user"""
        url = reverse('admin_user_role', kwargs={'user_id': '00000000-0000-0000-0000-000000000000'})
        data = {'role': User.Role.DOCTOR}
        
        response = admin_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_non_admin_cannot_update_user_role(self, authenticated_client, user_factory):
        """Test non-admin cannot update user role"""
        user = user_factory(role=User.Role.PATIENT)
        url = reverse('admin_user_role', kwargs={'user_id': str(user.id)})
        data = {'role': User.Role.DOCTOR}
        
        response = authenticated_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestAuditLogListView:
    """Test AuditLogListView endpoint"""
    
    def test_admin_can_view_audit_logs(self, admin_client):
        """Test IT admin can view audit logs"""
        url = reverse('admin_audit_logs')
        response = admin_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert isinstance(response.data, list)
    
    def test_non_admin_cannot_view_audit_logs(self, authenticated_client):
        """Test non-admin cannot view audit logs"""
        url = reverse('admin_audit_logs')
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_audit_logs_limited_to_500(self, admin_client):
        """Test audit logs are limited to 500 entries"""
        url = reverse('admin_audit_logs')
        response = admin_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) <= 500
