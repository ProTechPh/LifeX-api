import base64
import io
import uuid
import json
import random
import numpy as np
from datetime import timedelta
from urllib.parse import urlparse
from django.conf import settings
from django.core import signing
from django.utils import timezone
from rest_framework.exceptions import ValidationError
import requests

from accounts.models import User
from patients.models import Patient, FaceEnrollment
from patients.liveness import LivenessDetector


class FaceService:
    _insight_model = None

    @staticmethod
    def _load_insight_model():
        if FaceService._insight_model is None:
            from insightface.app import FaceAnalysis
            FaceService._insight_model = FaceAnalysis(name='buffalo_l')
            FaceService._insight_model.prepare(ctx_id=-1, det_size=(640, 640))
        return FaceService._insight_model

    @staticmethod
    def decode_image(base64_str):
        try:
            from PIL import Image
            image_bytes = base64.b64decode(base64_str)
            image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
            import numpy as np
            return np.array(image)
        except Exception as exc:
            raise ValidationError('Invalid image data') from exc

    @staticmethod
    def decode_image_bytes(image_bytes: bytes):
        try:
            from PIL import Image
            image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
            import numpy as np
            return np.array(image)
        except Exception as exc:
            raise ValidationError('Invalid image data') from exc

    @staticmethod
    def compute_embedding(image_array):
        import numpy as np
        model = FaceService._load_insight_model()
        faces = model.get(image_array)
        if not faces:
            raise ValidationError('No face detected')
        return faces[0].embedding

    @staticmethod
    def encode_embedding(embedding: np.ndarray) -> str:
        import numpy as np
        return base64.b64encode(embedding.astype(np.float32).tobytes()).decode('utf-8')

    @staticmethod
    def decode_embedding(encoded: str) -> np.ndarray:
        import numpy as np
        data = base64.b64decode(encoded)
        return np.frombuffer(data, dtype=np.float32)

    @staticmethod
    def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        import numpy as np
        denom = (np.linalg.norm(a) * np.linalg.norm(b))
        if denom == 0:
            return 0.0
        return float(np.dot(a, b) / denom)

    @staticmethod
    def issue_challenge():
        challenge_type = random.choice(['BLINK', 'TURN_LEFT', 'TURN_RIGHT'])
        payload = {
            'challenge_type': challenge_type,
            'jti': str(uuid.uuid4()),
        }
        signer = signing.TimestampSigner()
        token = signer.sign(json.dumps(payload))
        expires_at = timezone.now() + timedelta(seconds=settings.FACE_CHALLENGE_EXP_SECONDS)
        return {
            'challenge_token': token,
            'challenge_type': challenge_type,
            'expires_at': expires_at,
        }

    @staticmethod
    def verify_challenge(token):
        signer = signing.TimestampSigner()
        try:
            data = signer.unsign(token, max_age=settings.FACE_CHALLENGE_EXP_SECONDS)
            payload = json.loads(data)
            return payload
        except signing.BadSignature:
            raise ValidationError('Invalid or expired challenge token')

    @staticmethod
    def check_liveness(frames, challenge_type):
        """
        Simple but effective liveness detection using LivenessDetector
        Combines passive anti-spoofing with active challenge-response
        Returns (is_live, message) tuple
        """
        try:
            is_live, message = LivenessDetector.check_liveness(frames, challenge_type)
            if not is_live:
                print(f"Liveness check failed: {message}")
            return is_live, message
        except Exception as e:
            print(f"Liveness check exception: {e}")
            import traceback
            traceback.print_exc()
            return False, f"Liveness check error: {str(e)}"

    @staticmethod
    def handle_face_login(request):
        """
        Face login with challenge-response and liveness.
        Requires exactly 3 frames and a valid challenge token.
        """
        frames_b64 = request.data.get('frames', [])
        challenge_token = request.data.get('challenge_token')

        if not challenge_token:
            return {'error': 'challenge_token is required'}
        if not frames_b64 or len(frames_b64) < 3:
            return {'error': 'At least 3 frames are required'}

        # Keep a stable shape for challenge/liveness evaluation.
        frames_b64 = frames_b64[:3]

        try:
            challenge_payload = FaceService.verify_challenge(challenge_token)
            challenge_type = challenge_payload.get('challenge_type')
        except ValidationError as exc:
            detail = getattr(exc, 'detail', None)
            return {'error': str(detail[0] if isinstance(detail, list) and detail else detail or exc)}

        try:
            # Decode frames
            frames = [FaceService.decode_image(f) for f in frames_b64]
        except ValidationError as exc:
            detail = getattr(exc, 'detail', None)
            return {'error': str(detail[0] if isinstance(detail, list) and detail else detail or exc)}

        is_live, liveness_message = FaceService.check_liveness(frames, challenge_type)
        if not is_live:
            return {'error': liveness_message}
        
        try:
            # Compute embeddings
            embeddings = [FaceService.compute_embedding(frame) for frame in frames]
        except ValidationError as exc:
            detail = getattr(exc, 'detail', None)
            return {'error': str(detail[0] if isinstance(detail, list) and detail else detail or exc)}
        
        # Average if multiple frames
        if len(embeddings) > 1:
            input_embedding = np.mean(np.stack(embeddings), axis=0)
        else:
            input_embedding = embeddings[0]

        # Search through ALL face enrollments to find best match
        now = timezone.now()
        all_enrollments = FaceEnrollment.objects.filter(
            embedding_encrypted__isnull=False
        ).select_related('patient', 'patient__user')

        best_match = None
        best_score = 0.0
        best_enrollment = None

        for enrollment in all_enrollments:
            # Skip if locked
            if enrollment.is_locked(now):
                continue

            stored = FaceService.decode_embedding(enrollment.embedding_encrypted)
            score = FaceService.cosine_similarity(input_embedding, stored)

            if score > best_score:
                best_score = score
                best_enrollment = enrollment
                best_match = enrollment.patient

        # Check if best match is above threshold
        if best_score >= settings.FACE_MATCH_THRESHOLD:
            if best_enrollment:
                best_enrollment.last_match_score = best_score
                best_enrollment.failed_attempts = 0
                best_enrollment.failed_window_start = None
                best_enrollment.locked_until = None
                best_enrollment.save(update_fields=['last_match_score', 'failed_attempts', 'failed_window_start', 'locked_until'])
            
            user = best_match.user if best_match else None
            if not user:
                return {'error': 'Patient has no user account'}
            
            return {'user': user, 'match_score': best_score, 'patient_id': str(best_match.id)}

        # No good match found
        return {'error': 'No matching face found', 'best_score': best_score}

    @staticmethod
    def _register_failure(enrollment, now, score=None):
        window_start = enrollment.failed_window_start
        window = timedelta(minutes=settings.FACE_FAILED_WINDOW_MINUTES)
        if not window_start or (now - window_start) > window:
            enrollment.failed_window_start = now
            enrollment.failed_attempts = 1
        else:
            enrollment.failed_attempts += 1

        if score is not None:
            enrollment.last_match_score = score

        if enrollment.failed_attempts >= settings.FACE_MAX_FAILED_ATTEMPTS:
            enrollment.locked_until = now + timedelta(minutes=settings.FACE_LOCKOUT_MINUTES)
            enrollment.failed_attempts = 0
            enrollment.failed_window_start = None
        enrollment.save(update_fields=['failed_attempts', 'failed_window_start', 'locked_until', 'last_match_score'])

    @staticmethod
    def enroll(patient, images_b64):
        if not images_b64 or len(images_b64) < 1:
            raise ValidationError('At least 1 image is required')
        images = [FaceService.decode_image(b64) for b64 in images_b64]
        embeddings = [FaceService.compute_embedding(img) for img in images]
        embedding = np.mean(np.stack(embeddings), axis=0)
        encoded = FaceService.encode_embedding(embedding)
        enrollment, _ = FaceEnrollment.objects.get_or_create(patient=patient)
        enrollment.embedding_encrypted = encoded
        enrollment.last_match_score = None
        enrollment.failed_attempts = 0
        enrollment.failed_window_start = None
        enrollment.locked_until = None
        enrollment.save()
        return enrollment

    @staticmethod
    def enroll_from_url(patient, image_url: str):
        if not image_url:
            raise ValidationError('Image URL is required')
        parsed = urlparse(image_url)
        if parsed.scheme not in ('http', 'https'):
            raise ValidationError('Invalid image URL scheme')
        resp = requests.get(image_url, timeout=15)
        if resp.status_code != 200:
            raise ValidationError('Unable to fetch image')
        image = FaceService.decode_image_bytes(resp.content)
        embedding = FaceService.compute_embedding(image)
        encoded = FaceService.encode_embedding(embedding)
        enrollment, _ = FaceEnrollment.objects.get_or_create(patient=patient)
        enrollment.embedding_encrypted = encoded
        enrollment.last_match_score = None
        enrollment.failed_attempts = 0
        enrollment.failed_window_start = None
        enrollment.locked_until = None
        enrollment.save()
        return enrollment
