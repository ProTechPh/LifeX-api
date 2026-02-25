"""
Simple test to verify ID scan login implementation
Run with: .venv\Scripts\python.exe test_id_scan_implementation.py
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lifex_api.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

def test_imports():
    """Test that all modules can be imported"""
    print("Testing imports...")
    try:
        from patients.id_scan import IDScanService
        print("✓ IDScanService imported successfully")
        
        from patients.models import IDScanLoginSession
        print("✓ IDScanLoginSession model imported successfully")
        
        from accounts.serializers import IDScanLoginSerializer
        print("✓ IDScanLoginSerializer imported successfully")
        
        from accounts.views import IDScanInitiateView, IDScanLoginView
        print("✓ ID scan views imported successfully")
        
        return True
    except Exception as e:
        print(f"✗ Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_service_methods():
    """Test that service methods exist and have correct signatures"""
    print("\nTesting service methods...")
    try:
        from patients.id_scan import IDScanService
        
        # Check methods exist
        assert hasattr(IDScanService, 'initiate_login'), "initiate_login method missing"
        print("✓ initiate_login method exists")
        
        assert hasattr(IDScanService, 'verify_and_match'), "verify_and_match method missing"
        print("✓ verify_and_match method exists")
        
        assert hasattr(IDScanService, '_match_patient'), "_match_patient method missing"
        print("✓ _match_patient method exists")
        
        assert hasattr(IDScanService, '_calculate_name_similarity'), "_calculate_name_similarity method missing"
        print("✓ _calculate_name_similarity method exists")
        
        assert hasattr(IDScanService, '_string_similarity'), "_string_similarity method missing"
        print("✓ _string_similarity method exists")
        
        return True
    except Exception as e:
        print(f"✗ Service method test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_model_fields():
    """Test that model has correct fields"""
    print("\nTesting model fields...")
    try:
        from patients.models import IDScanLoginSession
        
        # Check fields exist
        fields = [f.name for f in IDScanLoginSession._meta.get_fields()]
        
        required_fields = ['id', 'session_id', 'session_token', 'patient', 
                          'used_for_login', 'used_at', 'created_at', 'expires_at']
        
        for field in required_fields:
            assert field in fields, f"Field {field} missing"
            print(f"✓ Field '{field}' exists")
        
        return True
    except Exception as e:
        print(f"✗ Model field test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_url_patterns():
    """Test that URL patterns are registered"""
    print("\nTesting URL patterns...")
    try:
        from django.urls import reverse
        
        # Try to reverse the URLs
        try:
            url = reverse('id_scan_initiate')
            print(f"✓ id_scan_initiate URL: {url}")
        except Exception as e:
            print(f"✗ id_scan_initiate URL not found: {e}")
            return False
        
        try:
            url = reverse('id_scan_login')
            print(f"✓ id_scan_login URL: {url}")
        except Exception as e:
            print(f"✗ id_scan_login URL not found: {e}")
            return False
        
        return True
    except Exception as e:
        print(f"✗ URL pattern test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_settings():
    """Test that settings are configured"""
    print("\nTesting settings...")
    try:
        from django.conf import settings
        
        assert hasattr(settings, 'DIDIT_LOGIN_WORKFLOW_ID'), "DIDIT_LOGIN_WORKFLOW_ID missing"
        print(f"✓ DIDIT_LOGIN_WORKFLOW_ID: {settings.DIDIT_LOGIN_WORKFLOW_ID}")
        
        assert hasattr(settings, 'ID_SCAN_LOGIN_CALLBACK_URL'), "ID_SCAN_LOGIN_CALLBACK_URL missing"
        print(f"✓ ID_SCAN_LOGIN_CALLBACK_URL: {settings.ID_SCAN_LOGIN_CALLBACK_URL}")
        
        assert hasattr(settings, 'ID_SCAN_SESSION_EXPIRY_MINUTES'), "ID_SCAN_SESSION_EXPIRY_MINUTES missing"
        print(f"✓ ID_SCAN_SESSION_EXPIRY_MINUTES: {settings.ID_SCAN_SESSION_EXPIRY_MINUTES}")
        
        return True
    except Exception as e:
        print(f"✗ Settings test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_string_similarity():
    """Test the string similarity function"""
    print("\nTesting string similarity function...")
    try:
        from patients.id_scan import IDScanService
        
        # Test exact match
        score = IDScanService._string_similarity("John Doe", "John Doe")
        assert score == 1.0, f"Exact match should be 1.0, got {score}"
        print(f"✓ Exact match: {score}")
        
        # Test similar strings
        score = IDScanService._string_similarity("John Doe", "John Smith")
        assert 0 < score < 1, f"Similar strings should be between 0 and 1, got {score}"
        print(f"✓ Similar strings: {score}")
        
        # Test different strings
        score = IDScanService._string_similarity("John Doe", "Jane Smith")
        print(f"✓ Different strings: {score}")
        
        return True
    except Exception as e:
        print(f"✗ String similarity test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("ID Scan Login Implementation Test")
    print("=" * 60)
    
    results = []
    
    results.append(("Imports", test_imports()))
    results.append(("Service Methods", test_service_methods()))
    results.append(("Model Fields", test_model_fields()))
    results.append(("URL Patterns", test_url_patterns()))
    results.append(("Settings", test_settings()))
    results.append(("String Similarity", test_string_similarity()))
    
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test_name:.<40} {status}")
    
    all_passed = all(result[1] for result in results)
    
    print("=" * 60)
    if all_passed:
        print("✓ All tests passed! ID scan login implementation is working.")
    else:
        print("✗ Some tests failed. Please review the errors above.")
    print("=" * 60)
    
    return 0 if all_passed else 1

if __name__ == '__main__':
    sys.exit(main())
