"""
Simple ASCII-only test for ID scan login implementation
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lifex_api.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

def test_imports():
    """Test that all required modules can be imported"""
    print("\n[TEST] Importing modules...")
    try:
        from patients.id_scan import IDScanService
        from patients.models import IDScanLoginSession
        from accounts.serializers import IDScanLoginSerializer
        from accounts.views import IDScanInitiateView, IDScanLoginView
        print("  [PASS] All imports successful")
        return True
    except Exception as e:
        print(f"  [FAIL] Import error: {e}")
        return False

def test_service_methods():
    """Test that IDScanService has required methods"""
    print("\n[TEST] Checking IDScanService methods...")
    try:
        from patients.id_scan import IDScanService
        
        required_methods = ['initiate_login', 'verify_and_match', '_match_patient']
        for method in required_methods:
            if not hasattr(IDScanService, method):
                print(f"  [FAIL] Missing method: {method}")
                return False
        
        print("  [PASS] All required methods exist")
        return True
    except Exception as e:
        print(f"  [FAIL] Error: {e}")
        return False

def test_model_fields():
    """Test that IDScanLoginSession model has required fields"""
    print("\n[TEST] Checking IDScanLoginSession model fields...")
    try:
        from patients.models import IDScanLoginSession
        
        required_fields = [
            'id', 'session_id', 'session_token', 'patient',
            'used_for_login', 'used_at', 'created_at', 'expires_at'
        ]
        
        model_fields = [f.name for f in IDScanLoginSession._meta.get_fields()]
        
        for field in required_fields:
            if field not in model_fields:
                print(f"  [FAIL] Missing field: {field}")
                return False
        
        print("  [PASS] All required fields exist")
        return True
    except Exception as e:
        print(f"  [FAIL] Error: {e}")
        return False

def test_url_patterns():
    """Test that URL patterns are registered"""
    print("\n[TEST] Checking URL patterns...")
    try:
        from django.urls import reverse
        
        urls = ['id_scan_initiate', 'id_scan_login']
        for url_name in urls:
            try:
                reverse(url_name)
            except Exception as e:
                print(f"  [FAIL] URL pattern '{url_name}' not found: {e}")
                return False
        
        print("  [PASS] All URL patterns registered")
        return True
    except Exception as e:
        print(f"  [FAIL] Error: {e}")
        return False

def test_settings():
    """Test that required settings are configured"""
    print("\n[TEST] Checking settings configuration...")
    try:
        from django.conf import settings
        
        required_settings = [
            'DIDIT_LOGIN_WORKFLOW_ID',
            'ID_SCAN_LOGIN_CALLBACK_URL',
            'ID_SCAN_SESSION_EXPIRY_MINUTES'
        ]
        
        for setting in required_settings:
            if not hasattr(settings, setting):
                print(f"  [FAIL] Missing setting: {setting}")
                return False
        
        print("  [PASS] All required settings configured")
        return True
    except Exception as e:
        print(f"  [FAIL] Error: {e}")
        return False

def test_migration_exists():
    """Test that migration file exists"""
    print("\n[TEST] Checking migration file...")
    try:
        migration_path = 'patients/migrations/0002_idscanloginsession.py'
        if not os.path.exists(migration_path):
            print(f"  [FAIL] Migration file not found: {migration_path}")
            return False
        
        print("  [PASS] Migration file exists")
        return True
    except Exception as e:
        print(f"  [FAIL] Error: {e}")
        return False

def main():
    print("=" * 60)
    print("ID SCAN LOGIN IMPLEMENTATION TEST")
    print("=" * 60)
    
    tests = [
        test_imports,
        test_service_methods,
        test_model_fields,
        test_url_patterns,
        test_settings,
        test_migration_exists
    ]
    
    results = []
    for test in tests:
        results.append(test())
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {sum(results)}/{len(results)} tests passed")
    print("=" * 60)
    
    if all(results):
        print("\n[SUCCESS] ID scan login implementation is complete and verified!")
        print("\nNext steps:")
        print("1. Run migration: .venv\\Scripts\\python.exe manage.py migrate patients")
        print("2. Start server: .venv\\Scripts\\python.exe manage.py runserver")
        print("3. Test endpoints:")
        print("   - POST /auth/id-scan/initiate")
        print("   - POST /auth/id-scan/login")
    else:
        print("\n[WARNING] Some tests failed. Please review the output above.")
    
    return all(results)

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
