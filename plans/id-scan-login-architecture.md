# ID Scan Login Architecture Plan

## Overview

Add ID scan login functionality that allows patients to authenticate using government-issued ID verification through Didit, similar to the existing face login system.

## Current System Analysis

### Existing Face Login Flow
1. Client requests challenge: `POST /auth/face/challenge`
2. Server returns challenge token and type (BLINK, TURN_LEFT, TURN_RIGHT)
3. Client captures frames and submits: `POST /auth/face/login`
4. Server verifies liveness, matches face embedding, returns JWT tokens

### Existing Didit Integration
- [`DiditClient`](integrations/didit.py) with `create_session()` and `retrieve_decision()`
- [`Patient`](patients/models.py) model has Didit fields:
  - `didit_verified`, `didit_status`, `didit_session_id`
  - `didit_id_number` (encrypted), `didit_extracted_first_name`, `didit_extracted_last_name`, `didit_extracted_dob`
- Used for patient registration/verification

## Proposed ID Scan Login Flow

### User Journey
1. User clicks "Login with ID Scan"
2. Frontend calls `POST /auth/id-scan/initiate`
3. Backend creates Didit session, returns `session_url` and `session_token`
4. Frontend redirects user to `session_url` (Didit platform)
5. User scans ID document on Didit platform
6. Didit redirects back to callback URL with `session_id` parameter
7. Frontend calls `POST /auth/id-scan/login` with `session_id`
8. Backend retrieves Didit decision, matches patient, returns JWT tokens

### Sequence Diagram
```
Client          Backend         Didit
  |               |               |
  |--initiate---->|               |
  |               |--create------>|
  |               |<--session-----|
  |<--url---------|               |
  |               |               |
  |----------redirect------------>|
  |<-------ID verification------->|
  |<-------callback redirect------|
  |               |               |
  |--login------->|               |
  |               |--retrieve---->|
  |               |<--decision----|
  |               |--match patient|
  |<--JWT tokens--|               |
```

## Implementation Components

### 1. New Service Class: IDScanService

**File**: [`patients/id_scan.py`](patients/id_scan.py)

**Purpose**: Handle ID scan login business logic, similar to [`FaceService`](patients/face.py)

**Methods**:

```python
class IDScanService:
    @staticmethod
    def initiate_login(callback_url: str) -> dict:
        """
        Creates a Didit verification session for login.
        
        Returns:
            {
                'session_id': str,
                'session_token': str,
                'session_url': str,
                'expires_at': datetime
            }
        """
        
    @staticmethod
    def verify_and_match(session_id: str) -> dict:
        """
        Retrieves Didit decision and matches patient.
        
        Returns:
            {
                'user': User,
                'patient_id': str,
                'verification_data': dict
            }
        
        Raises:
            ValidationError: If session invalid, not approved, or no match
        """
        
    @staticmethod
    def _match_patient(id_verification: dict) -> Patient:
        """
        Internal method to match patient based on ID data.
        
        Matching strategy (in priority order):
        1. Exact match on didit_session_id (if patient registered via Didit)
        2. Match on encrypted ID number + DOB
        3. Fuzzy match on name + DOB
        
        Returns:
            Patient object
            
        Raises:
            ValidationError: If no match or ambiguous match
        """
```

**Key Logic**:
- Use [`DiditClient`](integrations/didit.py) to interact with Didit API
- Validate session status is "Approved"
- Check session hasn't been used before (prevent replay)
- Match patient using extracted ID data
- Handle edge cases (no match, multiple matches, no user account)

### 2. New Model: IDScanLoginSession

**File**: [`patients/models.py`](patients/models.py)

**Purpose**: Track ID scan login sessions to prevent replay attacks

```python
class IDScanLoginSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    session_id = models.CharField(max_length=64, unique=True, db_index=True)
    session_token = models.CharField(max_length=128, null=True, blank=True)
    patient = models.ForeignKey(Patient, on_delete=models.SET_NULL, null=True, blank=True)
    used_for_login = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        indexes = [
            models.Index(fields=['session_id']),
            models.Index(fields=['created_at']),
        ]
```

**Purpose**:
- Track which sessions have been used for login
- Prevent session replay attacks
- Audit trail for security

### 3. New API Endpoints

**File**: [`accounts/views.py`](accounts/views.py)

#### Endpoint 1: Initiate ID Scan Login

```python
class IDScanInitiateView(APIView):
    permission_classes = [AllowAny]
    serializer_class = EmptySerializer
    
    def post(self, request):
        """
        POST /auth/id-scan/initiate
        
        Request: {}
        
        Response: {
            'session_id': 'uuid',
            'session_token': 'token',
            'session_url': 'https://verify.didit.me/session/...',
            'expires_at': '2026-02-11T08:00:00Z'
        }
        """
```

#### Endpoint 2: Complete ID Scan Login

```python
class IDScanLoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = IDScanLoginSerializer
    
    def post(self, request):
        """
        POST /auth/id-scan/login
        
        Request: {
            'session_id': 'uuid'
        }
        
        Response: {
            'access': 'jwt_access_token',
            'refresh': 'jwt_refresh_token',
            'patient_id': 'uuid'
        }
        
        Errors:
        - 400: Session not found, not approved, already used, or no match
        - 404: No matching patient found
        """
```

### 4. New Serializer

**File**: [`accounts/serializers.py`](accounts/serializers.py)

```python
class IDScanLoginSerializer(serializers.Serializer):
    session_id = serializers.CharField(required=True, max_length=64)
    
    def validate_session_id(self, value):
        # Validate format
        if not value:
            raise serializers.ValidationError('session_id is required')
        return value
```

### 5. URL Routing

**File**: [`accounts/urls.py`](accounts/urls.py)

Add routes:
```python
path('id-scan/initiate', IDScanInitiateView.as_view(), name='id_scan_initiate'),
path('id-scan/login', IDScanLoginView.as_view(), name='id_scan_login'),
```

### 6. Settings Configuration

**File**: [`lifex_api/settings.py`](lifex_api/settings.py)

Add settings:
```python
# ID Scan Login Settings
DIDIT_LOGIN_WORKFLOW_ID = os.getenv('DIDIT_LOGIN_WORKFLOW_ID', '')
ID_SCAN_LOGIN_CALLBACK_URL = os.getenv('ID_SCAN_LOGIN_CALLBACK_URL', 'http://localhost:3000/auth/id-scan/callback')
ID_SCAN_SESSION_EXPIRY_MINUTES = int(os.getenv('ID_SCAN_SESSION_EXPIRY_MINUTES', '30'))
```

**Environment Variables** (`.env`):
```bash
DIDIT_LOGIN_WORKFLOW_ID=your-workflow-id-here
ID_SCAN_LOGIN_CALLBACK_URL=https://yourapp.com/auth/id-scan/callback
ID_SCAN_SESSION_EXPIRY_MINUTES=30
```

## Patient Matching Strategy

### Priority Order

1. **Exact Session Match** (Highest Priority)
   - Match on `patient.didit_session_id == session_id`
   - Most reliable if patient was registered via Didit

2. **ID Number + DOB Match**
   - Match on encrypted `didit_id_number` + `didit_extracted_dob`
   - Requires decryption and comparison

3. **Fuzzy Name + DOB Match**
   - Match on name similarity + exact DOB
   - Use fuzzy string matching (e.g., Levenshtein distance)
   - Handle name variations (e.g., "John Doe" vs "Doe, John")

### Matching Logic

```python
def _match_patient(id_verification: dict) -> Patient:
    # Extract data from Didit response
    first_name = id_verification.get('first_name', '').strip()
    last_name = id_verification.get('last_name', '').strip()
    dob = id_verification.get('date_of_birth')  # YYYY-MM-DD
    doc_number = id_verification.get('document_number', '').strip()
    
    # Strategy 1: Exact session match
    patient = Patient.objects.filter(
        didit_session_id=session_id
    ).first()
    if patient:
        return patient
    
    # Strategy 2: ID number + DOB match
    if doc_number and dob:
        candidates = Patient.objects.filter(
            didit_extracted_dob=dob,
            didit_id_number__isnull=False
        )
        for candidate in candidates:
            # Compare encrypted ID numbers
            if candidate.didit_id_number == doc_number:
                return candidate
    
    # Strategy 3: Fuzzy name + DOB match
    if first_name and last_name and dob:
        candidates = Patient.objects.filter(
            Q(birthdate=dob) | Q(didit_extracted_dob=dob)
        )
        
        best_match = None
        best_score = 0
        
        for candidate in candidates:
            # Calculate name similarity
            score = calculate_name_similarity(
                first_name, last_name,
                candidate.didit_extracted_first_name or '',
                candidate.didit_extracted_last_name or '',
                candidate.full_name
            )
            
            if score > best_score and score >= 0.85:  # 85% threshold
                best_match = candidate
                best_score = score
        
        if best_match:
            return best_match
    
    # No match found
    raise ValidationError('No matching patient found')
```

## Security Considerations

### 1. Session Replay Prevention
- Track used sessions in [`IDScanLoginSession`](patients/models.py) model
- Mark session as `used_for_login=True` after successful login
- Reject subsequent login attempts with same session_id

### 2. Session Expiry
- Sessions expire after `ID_SCAN_SESSION_EXPIRY_MINUTES` (default: 30 minutes)
- Check `expires_at` before processing login
- Clean up expired sessions periodically

### 3. Rate Limiting
- Implement rate limiting on login endpoints
- Prevent brute force attempts
- Consider using Django rate limiting middleware

### 4. Audit Logging
- Log all login attempts (successful and failed)
- Use existing [`audit_log`](audit/utils.py) utility
- Track: session_id, patient_id, IP address, timestamp, result

### 5. Verification Status Validation
- Only accept sessions with status "Approved"
- Reject "Declined", "In Review", "Not Started"
- Return appropriate error messages

## Error Handling

### Error Scenarios

1. **Session Not Found**
   - Status: 400 Bad Request
   - Message: "Invalid session ID"

2. **Session Expired**
   - Status: 400 Bad Request
   - Message: "Session has expired"

3. **Session Already Used**
   - Status: 400 Bad Request
   - Message: "Session has already been used for login"

4. **Verification Not Approved**
   - Status: 400 Bad Request
   - Message: "ID verification not approved. Status: {status}"

5. **No Matching Patient**
   - Status: 404 Not Found
   - Message: "No patient account found matching your ID"

6. **Multiple Matches (Ambiguous)**
   - Status: 400 Bad Request
   - Message: "Multiple accounts found. Please contact support."

7. **Patient Has No User Account**
   - Status: 400 Bad Request
   - Message: "Patient account exists but no user login. Please contact support."

8. **Didit API Error**
   - Status: 500 Internal Server Error
   - Message: "Verification service error. Please try again."

## Database Migration

Create migration for [`IDScanLoginSession`](patients/models.py) model:

```bash
python manage.py makemigrations patients
python manage.py migrate
```

## Testing Considerations

### Unit Tests
- Test [`IDScanService`](patients/id_scan.py) methods
- Test patient matching logic with various scenarios
- Test session replay prevention
- Test expiry validation

### Integration Tests
- Test complete login flow
- Test with mock Didit responses
- Test error scenarios
- Test audit logging

### Test Cases
1. Successful login with exact session match
2. Successful login with ID number match
3. Successful login with fuzzy name match
4. Failed login - session not found
5. Failed login - session expired
6. Failed login - session already used
7. Failed login - verification declined
8. Failed login - no matching patient
9. Failed login - multiple ambiguous matches
10. Failed login - patient has no user account

## Frontend Integration

### Initiate Flow
```javascript
// 1. Initiate ID scan
const response = await fetch('/auth/id-scan/initiate', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' }
});
const { session_url, session_id } = await response.json();

// 2. Redirect to Didit
window.location.href = session_url;
```

### Callback Handling
```javascript
// On callback page (e.g., /auth/id-scan/callback)
const urlParams = new URLSearchParams(window.location.search);
const sessionId = urlParams.get('session_id');
const status = urlParams.get('status');

if (status === 'Approved') {
  // 3. Complete login
  const response = await fetch('/auth/id-scan/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId })
  });
  
  const { access, refresh } = await response.json();
  // Store tokens and redirect to dashboard
}
```

## Comparison with Face Login

| Aspect | Face Login | ID Scan Login |
|--------|-----------|---------------|
| **Flow** | Synchronous | Asynchronous (redirect) |
| **User Action** | Capture frames | Scan ID document |
| **Verification** | Local (InsightFace) | Remote (Didit) |
| **Challenge** | Liveness check | ID authenticity |
| **Matching** | Face embedding | ID data (name, DOB, ID#) |
| **Session** | Challenge token | Didit session |
| **Replay Prevention** | Challenge expiry | Session tracking |
| **Endpoints** | 2 (challenge, login) | 2 (initiate, login) |

## Implementation Order

1. ✅ **Architecture Analysis** - Complete
2. **Create [`IDScanService`](patients/id_scan.py)** - Core business logic
3. **Add [`IDScanLoginSession`](patients/models.py) model** - Database schema
4. **Create migration** - Database changes
5. **Add views to [`accounts/views.py`](accounts/views.py)** - API endpoints
6. **Add serializer to [`accounts/serializers.py`](accounts/serializers.py)** - Request validation
7. **Update [`accounts/urls.py`](accounts/urls.py)** - Routing
8. **Update [`lifex_api/settings.py`](lifex_api/settings.py)** - Configuration
9. **Write tests** - Unit and integration tests
10. **Update documentation** - API docs and README

## Configuration Checklist

Before deployment, ensure:
- [ ] `DIDIT_LOGIN_WORKFLOW_ID` is set in environment
- [ ] `ID_SCAN_LOGIN_CALLBACK_URL` points to correct frontend URL
- [ ] Didit workflow is configured for ID verification
- [ ] Callback URL is whitelisted in Didit dashboard
- [ ] Rate limiting is configured
- [ ] Audit logging is enabled
- [ ] Session cleanup cron job is scheduled

## Future Enhancements

1. **Multi-factor Authentication**
   - Combine ID scan + face login for higher security
   - Require both for sensitive operations

2. **Session Cleanup**
   - Periodic cleanup of expired sessions
   - Django management command or Celery task

3. **Analytics**
   - Track login success/failure rates
   - Monitor verification times
   - Identify common failure reasons

4. **Biometric Binding**
   - Link ID scan with face enrollment
   - Verify face matches ID photo

5. **Document Type Support**
   - Support multiple ID types (passport, driver's license, etc.)
   - Country-specific validation rules

## Questions for Clarification

1. Should we allow login if patient exists but has no user account?
2. What should happen if multiple patients match the ID data?
3. Should we update patient's Didit fields on successful login?
4. Do we need to store the Didit verification data for audit purposes?
5. Should there be a maximum number of login attempts per session?
6. What's the desired behavior for "In Review" status?

## Summary

This plan provides a comprehensive architecture for adding ID scan login functionality that mirrors the existing face login system while leveraging the Didit integration. The implementation follows Django best practices, includes robust security measures, and provides clear error handling for a smooth user experience.
