"""
Comprehensive tests for audit app
"""
import pytest
from django.test import RequestFactory
from accounts.models import User
from patients.models import Patient
from audit.models import AuditLog
from audit.utils import audit_log
from audit.middleware import AuditMiddleware


@pytest.mark.unit
@pytest.mark.django_db
class TestAuditLogModel:
    """Test AuditLog model"""
    
    def test_create_audit_log(self, user_factory):
        """Test creating an audit log entry"""
        user = user_factory()
        log = AuditLog.objects.create(
            user=user,
            action=AuditLog.Action.VIEW,
            resource_type='patient',
            resource_id='123'
        )
        
        assert log.user == user
        assert log.action == AuditLog.Action.VIEW
        assert log.resource_type == 'patient'
        assert log.resource_id == '123'
        assert log.created_at is not None
    
    def test_audit_log_action_choices(self):
        """Test audit log action choices"""
        assert AuditLog.Action.VIEW == 'VIEW'
        assert AuditLog.Action.UPDATE == 'UPDATE'
        assert AuditLog.Action.CREATE == 'CREATE'
        assert AuditLog.Action.DELETE == 'DELETE'
        assert AuditLog.Action.LOGIN == 'LOGIN'
        assert AuditLog.Action.QUEUE == 'QUEUE'
    
    def test_audit_log_with_patient(self, user_factory, patient_factory):
        """Test audit log with patient reference"""
        user = user_factory()
        patient = patient_factory()
        
        log = AuditLog.objects.create(
            user=user,
            action=AuditLog.Action.VIEW,
            resource_type='patient',
            patient=patient
        )
        
        assert log.patient == patient
    
    def test_audit_log_without_user(self):
        """Test audit log can be created without user"""
        log = AuditLog.objects.create(
            action=AuditLog.Action.VIEW,
            resource_type='public'
        )
        
        assert log.user is None
    
    def test_audit_log_with_ip_and_user_agent(self, user_factory):
        """Test audit log with IP address and user agent"""
        user = user_factory()
        log = AuditLog.objects.create(
            user=user,
            action=AuditLog.Action.LOGIN,
            resource_type='auth',
            ip_address='192.168.1.1',
            user_agent='Mozilla/5.0'
        )
        
        assert log.ip_address == '192.168.1.1'
        assert log.user_agent == 'Mozilla/5.0'


@pytest.mark.unit
@pytest.mark.django_db
class TestAuditUtils:
    """Test audit utility functions"""
    
    def test_audit_log_creates_entry(self, user_factory):
        """Test audit_log utility creates log entry"""
        user = user_factory()
        factory = RequestFactory()
        request = factory.get('/')
        request.user = user
        request.META['REMOTE_ADDR'] = '127.0.0.1'
        request.META['HTTP_USER_AGENT'] = 'TestAgent'
        
        audit_log(
            request,
            action='VIEW',
            resource_type='test',
            resource_id='123'
        )
        
        logs = AuditLog.objects.filter(
            user=user,
            action='VIEW',
            resource_type='test',
            resource_id='123'
        )
        assert logs.count() == 1
        assert logs.first().ip_address == '127.0.0.1'
        assert logs.first().user_agent == 'TestAgent'
    
    def test_audit_log_with_patient(self, user_factory, patient_factory):
        """Test audit_log with patient"""
        user = user_factory()
        patient = patient_factory()
        factory = RequestFactory()
        request = factory.get('/')
        request.user = user
        
        audit_log(
            request,
            action='VIEW',
            resource_type='patient',
            patient=patient
        )
        
        logs = AuditLog.objects.filter(patient=patient)
        assert logs.count() == 1
    
    def test_audit_log_without_user(self):
        """Test audit_log without authenticated user"""
        from django.contrib.auth.models import AnonymousUser
        factory = RequestFactory()
        request = factory.get('/')
        request.user = AnonymousUser()
        
        audit_log(
            request,
            action='VIEW',
            resource_type='public'
        )
        
        logs = AuditLog.objects.filter(resource_type='public')
        assert logs.count() == 1
        assert logs.first().user is None


@pytest.mark.unit
@pytest.mark.django_db
class TestAuditMiddleware:
    """Test AuditMiddleware"""
    
    def test_middleware_processes_request(self, user_factory):
        """Test middleware processes requests"""
        user = user_factory()
        factory = RequestFactory()
        request = factory.get('/api/test/')
        request.user = user
        
        def get_response(request):
            from django.http import HttpResponse
            return HttpResponse('OK')
        
        middleware = AuditMiddleware(get_response)
        response = middleware(request)
        
        assert response.status_code == 200
    
    def test_middleware_handles_unauthenticated(self):
        """Test middleware handles unauthenticated requests"""
        from django.contrib.auth.models import AnonymousUser
        factory = RequestFactory()
        request = factory.get('/api/test/')
        request.user = AnonymousUser()
        
        def get_response(request):
            from django.http import HttpResponse
            return HttpResponse('OK')
        
        middleware = AuditMiddleware(get_response)
        response = middleware(request)
        
        assert response.status_code == 200
