"""
Tests for patient registration functionality
"""
import pytest
from unittest.mock import patch
from accounts.models import User
from patients.models import Patient


@pytest.mark.django_db
class TestRegistrationDidit:
    """Test patient registration with Didit verification"""
    
    @patch('patients.registration_views.DiditClient.retrieve_decision')
    def test_registration_complete_approved(self, mock_retrieve, api_client, user_factory):
        """Test completing registration with approved Didit verification"""
        # Mock Didit response
        mock_retrieve.return_value = {
            'status': 'Approved',
            'session_number': 1234,
            'id_verifications': [
                {
                    'first_name': 'Jane',
                    'last_name': 'Doe',
                    'date_of_birth': '1990-01-01',
                    'document_number': 'ID123',
                }
            ]
        }
        
        # Create receptionist
        receptionist = user_factory(username='recept', role=User.Role.RECEPTIONIST)
        api_client.force_authenticate(user=receptionist)
        
        # Complete registration
        payload = {
            'session_id': 'session-123',
            'email': 'jane@example.com',
            'phone': '+1234567890',
        }
        resp = api_client.post('/registration/complete', payload, format='json')
        
        assert resp.status_code == 200
        assert Patient.objects.count() == 1
        patient = Patient.objects.first()
        assert patient.didit_verified is True
        assert patient.full_name == 'Jane Doe'
