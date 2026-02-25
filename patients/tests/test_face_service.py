"""
Comprehensive tests for patients FaceService
"""
import pytest
import numpy as np
import base64
from unittest.mock import patch, MagicMock
from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from patients.face import FaceService
from patients.models import FaceEnrollment


@pytest.mark.unit
class TestFaceServiceImageDecoding:
    """Test FaceService image decoding methods"""
    
    def test_decode_image_valid_base64(self):
        """Test decoding valid base64 image"""
        # Create a simple 10x10 RGB image
        from PIL import Image
        import io
        img = Image.new('RGB', (10, 10), color='red')
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_bytes = buffer.getvalue()
        b64_str = base64.b64encode(img_bytes).decode('utf-8')
        
        result = FaceService.decode_image(b64_str)
        
        assert isinstance(result, np.ndarray)
        assert result.shape == (10, 10, 3)
    
    def test_decode_image_invalid_base64(self):
        """Test decoding invalid base64 raises ValidationError"""
        with pytest.raises(ValidationError, match='Invalid image data'):
            FaceService.decode_image('invalid_base64')
    
    def test_decode_image_bytes_valid(self):
        """Test decoding valid image bytes"""
        from PIL import Image
        import io
        img = Image.new('RGB', (10, 10), color='blue')
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_bytes = buffer.getvalue()
        
        result = FaceService.decode_image_bytes(img_bytes)
        
        assert isinstance(result, np.ndarray)
        assert result.shape == (10, 10, 3)
    
    def test_decode_image_bytes_invalid(self):
        """Test decoding invalid bytes raises ValidationError"""
        with pytest.raises(ValidationError, match='Invalid image data'):
            FaceService.decode_image_bytes(b'invalid_image_data')


@pytest.mark.unit
class TestFaceServiceEmbedding:
    """Test FaceService embedding methods"""
    
    def test_encode_embedding(self):
        """Test encoding numpy array to base64"""
        embedding = np.array([0.1, 0.2, 0.3, 0.4], dtype=np.float32)
        
        encoded = FaceService.encode_embedding(embedding)
        
        assert isinstance(encoded, str)
        assert len(encoded) > 0
    
    def test_decode_embedding(self):
        """Test decoding base64 to numpy array"""
        original = np.array([0.1, 0.2, 0.3, 0.4], dtype=np.float32)
        encoded = FaceService.encode_embedding(original)
        
        decoded = FaceService.decode_embedding(encoded)
        
        assert isinstance(decoded, np.ndarray)
        assert decoded.dtype == np.float32
        np.testing.assert_array_almost_equal(decoded, original)
    
    def test_encode_decode_roundtrip(self):
        """Test encoding and decoding roundtrip"""
        original = np.random.rand(512).astype(np.float32)
        
        encoded = FaceService.encode_embedding(original)
        decoded = FaceService.decode_embedding(encoded)
        
        np.testing.assert_array_almost_equal(decoded, original)


@pytest.mark.unit
class TestFaceServiceCosineSimilarity:
    """Test FaceService cosine similarity"""
    
    def test_cosine_similarity_identical_vectors(self):
        """Test cosine similarity of identical vectors"""
        a = np.array([1.0, 2.0, 3.0])
        b = np.array([1.0, 2.0, 3.0])
        
        similarity = FaceService.cosine_similarity(a, b)
        
        assert abs(similarity - 1.0) < 0.0001
    
    def test_cosine_similarity_orthogonal_vectors(self):
        """Test cosine similarity of orthogonal vectors"""
        a = np.array([1.0, 0.0, 0.0])
        b = np.array([0.0, 1.0, 0.0])
        
        similarity = FaceService.cosine_similarity(a, b)
        
        assert abs(similarity - 0.0) < 0.0001
    
    def test_cosine_similarity_opposite_vectors(self):
        """Test cosine similarity of opposite vectors"""
        a = np.array([1.0, 2.0, 3.0])
        b = np.array([-1.0, -2.0, -3.0])
        
        similarity = FaceService.cosine_similarity(a, b)
        
        assert abs(similarity - (-1.0)) < 0.0001
    
    def test_cosine_similarity_zero_vector(self):
        """Test cosine similarity with zero vector"""
        a = np.array([1.0, 2.0, 3.0])
        b = np.array([0.0, 0.0, 0.0])
        
        similarity = FaceService.cosine_similarity(a, b)
        
        assert similarity == 0.0


@pytest.mark.unit
class TestFaceServiceChallenge:
    """Test FaceService challenge methods"""
    
    def test_issue_challenge_returns_valid_structure(self):
        """Test issue_challenge returns proper structure"""
        challenge = FaceService.issue_challenge()
        
        assert 'challenge_token' in challenge
        assert 'challenge_type' in challenge
        assert 'expires_at' in challenge
        assert challenge['challenge_type'] in ['BLINK', 'TURN_LEFT', 'TURN_RIGHT']
    
    def test_verify_challenge_valid_token(self):
        """Test verifying valid challenge token"""
        challenge = FaceService.issue_challenge()
        token = challenge['challenge_token']
        
        payload = FaceService.verify_challenge(token)
        
        assert 'challenge_type' in payload
        assert 'jti' in payload
    
    def test_verify_challenge_invalid_token(self):
        """Test verifying invalid challenge token"""
        with pytest.raises(ValidationError, match='Invalid or expired challenge token'):
            FaceService.verify_challenge('invalid_token')
    
    @patch('patients.face.settings.FACE_CHALLENGE_EXP_SECONDS', 0)
    def test_verify_challenge_expired_token(self):
        """Test verifying expired challenge token"""
        import time
        challenge = FaceService.issue_challenge()
        token = challenge['challenge_token']
        time.sleep(1)  # Wait for token to expire
        
        with pytest.raises(ValidationError, match='Invalid or expired challenge token'):
            FaceService.verify_challenge(token)


@pytest.mark.unit
@pytest.mark.django_db
class TestFaceServiceEnroll:
    """Test FaceService enrollment methods"""
    
    @patch('patients.face.FaceService.compute_embedding')
    @patch('patients.face.FaceService.decode_image')
    def test_enroll_creates_face_enrollment(self, mock_decode, mock_compute, patient_factory):
        """Test enroll creates face enrollment"""
        patient = patient_factory()
        mock_decode.return_value = np.zeros((100, 100, 3))
        mock_compute.return_value = np.random.rand(512).astype(np.float32)
        
        enrollment = FaceService.enroll(patient, ['base64_image1', 'base64_image2'])
        
        assert enrollment.patient == patient
        assert enrollment.embedding_encrypted is not None
        assert enrollment.failed_attempts == 0
        assert enrollment.last_match_score is None
    
    @patch('patients.face.FaceService.compute_embedding')
    @patch('patients.face.FaceService.decode_image')
    def test_enroll_updates_existing_enrollment(self, mock_decode, mock_compute, patient_factory):
        """Test enroll updates existing enrollment"""
        patient = patient_factory()
        FaceEnrollment.objects.create(patient=patient, embedding_encrypted='old_data')
        
        mock_decode.return_value = np.zeros((100, 100, 3))
        mock_compute.return_value = np.random.rand(512).astype(np.float32)
        
        enrollment = FaceService.enroll(patient, ['base64_image1'])
        
        assert FaceEnrollment.objects.filter(patient=patient).count() == 1
        assert enrollment.embedding_encrypted != 'old_data'
    
    def test_enroll_requires_at_least_one_image(self, patient_factory):
        """Test enroll requires at least one image"""
        patient = patient_factory()
        
        with pytest.raises(ValidationError, match='At least 1 image is required'):
            FaceService.enroll(patient, [])
    
    @patch('patients.face.requests.get')
    @patch('patients.face.FaceService.compute_embedding')
    @patch('patients.face.FaceService.decode_image_bytes')
    def test_enroll_from_url_success(self, mock_decode, mock_compute, mock_get, patient_factory):
        """Test enrolling from URL"""
        patient = patient_factory()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b'fake_image_data'
        mock_get.return_value = mock_response
        mock_decode.return_value = np.zeros((100, 100, 3))
        mock_compute.return_value = np.random.rand(512).astype(np.float32)
        
        enrollment = FaceService.enroll_from_url(patient, 'https://example.com/image.jpg')
        
        assert enrollment.patient == patient
        assert enrollment.embedding_encrypted is not None
    
    def test_enroll_from_url_invalid_scheme(self, patient_factory):
        """Test enroll from URL with invalid scheme"""
        patient = patient_factory()
        
        with pytest.raises(ValidationError, match='Invalid image URL scheme'):
            FaceService.enroll_from_url(patient, 'ftp://example.com/image.jpg')
    
    @patch('patients.face.requests.get')
    def test_enroll_from_url_fetch_failure(self, mock_get, patient_factory):
        """Test enroll from URL when fetch fails"""
        patient = patient_factory()
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response
        
        with pytest.raises(ValidationError, match='Unable to fetch image'):
            FaceService.enroll_from_url(patient, 'https://example.com/notfound.jpg')


@pytest.mark.unit
@pytest.mark.django_db
class TestFaceServiceLogin:
    """Test FaceService login methods"""
    
    @patch('patients.face.FaceService.check_liveness')
    @patch('patients.face.FaceService.compute_embedding')
    @patch('patients.face.FaceService.decode_image')
    @patch('patients.face.FaceService.verify_challenge')
    def test_handle_face_login_success(
        self, mock_verify, mock_decode, mock_compute, mock_liveness,
        patient_factory, user_factory
    ):
        """Test successful face login"""
        user = user_factory()
        patient = patient_factory(user=user)
        enrollment = FaceEnrollment.objects.create(
            patient=patient,
            embedding_encrypted=FaceService.encode_embedding(np.random.rand(512).astype(np.float32))
        )
        
        mock_verify.return_value = {'challenge_type': 'BLINK'}
        mock_decode.return_value = np.zeros((100, 100, 3))
        mock_compute.return_value = np.random.rand(512).astype(np.float32)
        mock_liveness.return_value = (True, 'Liveness check passed')
        
        request = MagicMock()
        request.data = {
            'frames': ['frame1', 'frame2', 'frame3'],
            'challenge_token': 'test_token'
        }
        
        with patch('patients.face.settings.FACE_MATCH_THRESHOLD', 0.0):
            result = FaceService.handle_face_login(request)
        
        assert 'user' in result
        assert result['user'] == user
        assert 'match_score' in result
        assert 'patient_id' in result
    
    @patch('patients.face.FaceService.verify_challenge')
    def test_handle_face_login_insufficient_frames(self, mock_verify):
        """Test face login with insufficient frames"""
        mock_verify.return_value = {'challenge_type': 'BLINK'}
        
        request = MagicMock()
        request.data = {
            'frames': ['frame1', 'frame2'],
            'challenge_token': 'test_token'
        }
        
        result = FaceService.handle_face_login(request)
        
        assert 'error' in result
        assert 'At least 3 frames are required' in result['error']
    
    def test_handle_face_login_missing_token(self):
        """Test face login without challenge token"""
        request = MagicMock()
        request.data = {
            'frames': ['frame1', 'frame2', 'frame3']
        }
        
        result = FaceService.handle_face_login(request)
        
        assert 'error' in result
        assert 'challenge_token is required' in result['error']
    
    @patch('patients.face.FaceService.check_liveness')
    @patch('patients.face.FaceService.decode_image')
    @patch('patients.face.FaceService.verify_challenge')
    def test_handle_face_login_liveness_failure(
        self, mock_verify, mock_decode, mock_liveness
    ):
        """Test face login with liveness check failure"""
        mock_verify.return_value = {'challenge_type': 'BLINK'}
        mock_decode.return_value = np.zeros((100, 100, 3))
        mock_liveness.return_value = (False, 'Liveness check failed')
        
        request = MagicMock()
        request.data = {
            'frames': ['frame1', 'frame2', 'frame3'],
            'challenge_token': 'test_token'
        }
        
        result = FaceService.handle_face_login(request)
        
        assert 'error' in result
        assert 'Liveness check failed' in result['error']


@pytest.mark.unit
@pytest.mark.django_db
class TestFaceServiceFailureHandling:
    """Test FaceService failure handling"""
    
    def test_register_failure_increments_attempts(self, patient_factory):
        """Test registering failure increments attempts"""
        patient = patient_factory()
        enrollment = FaceEnrollment.objects.create(patient=patient)
        now = timezone.now()
        
        FaceService._register_failure(enrollment, now, score=0.3)
        
        enrollment.refresh_from_db()
        assert enrollment.failed_attempts == 1
        assert enrollment.failed_window_start is not None
        assert enrollment.last_match_score == 0.3
    
    def test_register_failure_locks_after_max_attempts(self, patient_factory):
        """Test account locks after max failed attempts"""
        patient = patient_factory()
        enrollment = FaceEnrollment.objects.create(
            patient=patient,
            failed_attempts=4,
            failed_window_start=timezone.now()
        )
        now = timezone.now()
        
        with patch('patients.face.settings.FACE_MAX_FAILED_ATTEMPTS', 5):
            with patch('patients.face.settings.FACE_LOCKOUT_MINUTES', 60):
                FaceService._register_failure(enrollment, now)
        
        enrollment.refresh_from_db()
        assert enrollment.locked_until is not None
        assert enrollment.locked_until > now
        assert enrollment.failed_attempts == 0  # Reset after lock
