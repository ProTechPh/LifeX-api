import uuid
from datetime import datetime
from django.conf import settings
from django.utils import timezone
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.utils.text import slugify
from django.http import HttpResponseRedirect, HttpResponse
from django.db.models import Q
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from lifex_api.serializers import EmptySerializer
from accounts.models import User
from accounts.permissions import IsRole
from audit.utils import audit_log
from integrations.didit import DiditClient
from patients.models import Patient
from patients.serializers import RegistrationCompleteSerializer
from patients.face import FaceService
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes


def _extract_id_verification(data):
    id_verifications = data.get('id_verifications') or []
    if not id_verifications:
        return {}
    doc = id_verifications[0]
    doc = id_verifications[0]
    full_name_raw = doc.get('full_name')
    first_name_raw = doc.get('first_name')
    
    # Split first name if it contains spaces (Didit often combines them)
    first_name = first_name_raw
    middle_name = None
    if first_name_raw and ' ' in first_name_raw:
        parts = first_name_raw.split(' ', 1)
        first_name = parts[0]
        middle_name = parts[1]

    return {
        'full_name': full_name_raw,
        'first_name': first_name,
        'middle_name': middle_name,
        'last_name': doc.get('last_name'),
        'date_of_birth': doc.get('date_of_birth'),
        'address': doc.get('formatted_address') or doc.get('address'),
        'document_number': doc.get('document_number') or doc.get('personal_number'),
        'sex': doc.get('sex') or doc.get('gender'),
        'eye_color': doc.get('eye_color') or doc.get('eyeColor'),
        'height': doc.get('height'),
        'weight': doc.get('weight'),
        'religion': doc.get('religion'),
        'birthplace': doc.get('place_of_birth') or doc.get('birthplace'),
        'civil_status': doc.get('civil_status') or doc.get('marital_status'),
        'nationality': doc.get('nationality'),
    }


def _generate_username(base, session_id):
    base = slugify(base or '') or 'patient'
    suffix = (session_id or '')[-6:]
    candidate = f"{base}_{suffix}" if suffix else base
    if not User.objects.filter(username=candidate).exists():
        return candidate
    i = 2
    while True:
        alt = f"{candidate}_{i}"
        if not User.objects.filter(username=alt).exists():
            return alt
        i += 1


def _ensure_patient_from_didit(session_id, data, extracted, contact_details, status_value):
    full_name = (extracted.get('full_name') or '').strip()
    if not full_name:
        full_name = f"{extracted.get('first_name','').strip()} {extracted.get('last_name','').strip()}".strip()

    if not full_name:
        full_name = 'Unknown'

    birthdate = extracted.get('date_of_birth')
    if isinstance(birthdate, str):
        try:
            birthdate = datetime.fromisoformat(birthdate).date()
        except ValueError:
            birthdate = timezone.now().date()
    if birthdate is None:
        birthdate = timezone.now().date()

    email = contact_details.get('email')
    phone = contact_details.get('phone')
    address = extracted.get('address')
    sex = extracted.get('sex')
    eye_color = extracted.get('eye_color')
    height = extracted.get('height')
    weight = extracted.get('weight')
    sex = extracted.get('sex')
    eye_color = extracted.get('eye_color')
    height = extracted.get('height')
    weight = extracted.get('weight')
    religion = extracted.get('religion')
    middle_name = extracted.get('middle_name')
    suffix = extracted.get('suffix')
    birthplace = extracted.get('birthplace')
    zip_code = extracted.get('zip_code')
    civil_status = extracted.get('civil_status')
    nationality = extracted.get('nationality')
    emergency_contact_name = contact_details.get('emergency_contact_name')
    emergency_contact_phone = contact_details.get('emergency_contact_phone')
    ssn = extracted.get('ssn')

    existing_patient = Patient.objects.filter(didit_session_id=session_id).first()
    if existing_patient:
        return existing_patient, existing_patient.user, False

    # Check for duplicate patient by demographics (First, Last, DOB)
    first_name_match = extracted.get('first_name','').strip()
    last_name_match = extracted.get('last_name','').strip()
    
    if first_name_match and last_name_match and birthdate:
        full_name_match = f"{first_name_match} {last_name_match}".strip()
        duplicate_check = Patient.objects.filter(
            birthdate=birthdate
        ).filter(
            Q(
                didit_extracted_first_name__iexact=first_name_match,
                didit_extracted_last_name__iexact=last_name_match
            ) | Q(full_name__iexact=full_name_match)
        ).exclude(didit_session_id=session_id).first()

        if duplicate_check:
            # Found a match!
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                detail={"error": f"Patient with name '{first_name_match} {last_name_match}' and birthdate {birthdate} is already registered."}
            )

    username = None
    if email:
        username = email.split('@')[0]
    else:
        username = _generate_username(full_name, session_id)

    user = None
    existing_user = User.objects.filter(email=email).first() if email else None
    if existing_user:
        user = existing_user
    else:
        if User.objects.filter(username=username).exists():
            username = _generate_username(username, session_id)
        user = User.objects.create_user(username=username, email=email, role=User.Role.PATIENT)

    patient = Patient.objects.create(
        user=user,
        full_name=full_name,
        birthdate=birthdate,
        phone=phone,
        email=email,
        address=address,
        sex=sex,
        eye_color=eye_color,
        height=height,
        weight=weight,
        religion=religion,
        middle_name=middle_name,
        suffix=suffix,
        birthplace=birthplace,
        zip_code=zip_code,
        civil_status=civil_status,
        nationality=nationality,
        emergency_contact_name=emergency_contact_name,
        emergency_contact_phone=emergency_contact_phone,
        ssn=ssn,
        didit_verified=(status_value == Patient.DiditStatus.APPROVED),
        didit_status=status_value,
        didit_session_id=session_id,
        didit_session_number=data.get('session_number'),
        didit_verified_at=timezone.now(),
        didit_id_number=extracted.get('document_number'),
        didit_extracted_first_name=extracted.get('first_name'),
        didit_extracted_last_name=extracted.get('last_name'),
        didit_extracted_dob=birthdate,
    )
    return patient, user, True


class StartDiditView(APIView):
    permission_classes = [AllowAny]
    serializer_class = EmptySerializer

    @extend_schema(request=None)
    def post(self, request):
        if not settings.DIDIT_API_KEY or not settings.DIDIT_WORKFLOW_ID or not settings.DIDIT_CALLBACK_URL:
            return Response({'detail': 'Didit not configured'}, status=status.HTTP_400_BAD_REQUEST)
        vendor_data = str(uuid.uuid4())
        metadata = {'receptionist_id': str(request.user.id)}
        client = DiditClient()
        session = client.create_session(
            workflow_id=settings.DIDIT_WORKFLOW_ID,
            vendor_data=vendor_data,
            callback_url=settings.DIDIT_CALLBACK_URL,
            metadata=metadata,
        )
        audit_log(request, action='CREATE', resource_type='didit_session', resource_id=session.get('session_id'))
        return Response({
            'session_id': session.get('session_id'),
            'session_number': session.get('session_number'),
            'url': session.get('url'),
        })


class DiditCallbackView(APIView):
    permission_classes = [AllowAny]
    serializer_class = EmptySerializer

    @extend_schema(
        parameters=[
            OpenApiParameter('verificationSessionId', OpenApiTypes.STR, required=False),
            OpenApiParameter('session_id', OpenApiTypes.STR, required=False),
        ],
        request=None,
    )
    def get(self, request):
        session_id = request.query_params.get('verificationSessionId') or request.query_params.get('session_id')
        if not session_id:
            return Response({'detail': 'session_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        client = DiditClient()
        data = client.retrieve_decision(session_id)
        status_value = data.get('status')
        extracted = _extract_id_verification(data)
        contact_details = data.get('contact_details') or {}

        if status_value == Patient.DiditStatus.DECLINED:
             # Return HTML to notify parent about decline and close popup
            return HttpResponse(
                f"""
                <html>
                    <body>
                        <script>
                            if (window.opener) {{
                                window.opener.postMessage({{ type: 'didit-complete', sessionId: '{session_id}', status: 'Declined' }}, '*');
                            }}
                            window.close();
                            document.body.innerHTML = "<h1>Verification Declined</h1><p>You can close this window now.</p>";
                        </script>
                    </body>
                </html>
                """,
                content_type='text/html'
            )

        # Return HTML to notify parent and close popup
        return HttpResponse(
            f"""
            <html>
                <body>
                    <script>
                        // Notify the parent window
                        if (window.opener) {{
                            window.opener.postMessage({{ type: 'didit-complete', sessionId: '{session_id}', status: '{status_value}' }}, '*');
                        }}
                        // Close this window
                        window.close();
                        // Fallback text if close is blocked
                        document.body.innerHTML = "<h1>Verification Complete</h1><p>You can close this window now.</p>";
                    </script>
                </body>
            </html>
            """,
            content_type='text/html'
        )


class DiditStatusView(APIView):
    permission_classes = [AllowAny]
    serializer_class = EmptySerializer

    @extend_schema(
        parameters=[OpenApiParameter('session_id', OpenApiTypes.STR, required=True)],
        request=None,
    )
    def get(self, request):
        session_id = request.query_params.get('session_id')
        if not session_id:
            return Response({'detail': 'session_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        client = DiditClient()
        data = client.retrieve_decision(session_id)
        status_value = data.get('status')
        extracted = _extract_id_verification(data)
        return Response({'session_id': session_id, 'status': status_value, 'extracted': extracted})


class RegistrationCompleteView(APIView):
    permission_classes = [AllowAny]
    serializer_class = RegistrationCompleteSerializer

    @extend_schema(request=RegistrationCompleteSerializer)
    def post(self, request):
        serializer = RegistrationCompleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session_id = serializer.validated_data['session_id']
        client = DiditClient()
        data = client.retrieve_decision(session_id)
        status_value = data.get('status')
        extracted = _extract_id_verification(data)
        contact_details = data.get('contact_details') or {}

        if status_value not in [Patient.DiditStatus.APPROVED, Patient.DiditStatus.IN_REVIEW]:
            return Response({'detail': f'Didit status is {status_value}'}, status=status.HTTP_400_BAD_REQUEST)

        # Allow manual overrides, but default to Didit data
        if serializer.validated_data.get('email'):
            contact_details['email'] = serializer.validated_data.get('email')
        if serializer.validated_data.get('phone'):
            contact_details['phone'] = serializer.validated_data.get('phone')
        if serializer.validated_data.get('address'):
            extracted['address'] = serializer.validated_data.get('address')
        
        # Map extended fields from serializer to extracted/contact_details
        fields_map = {
            'first_name': extracted,
            'middle_name': extracted,
            'last_name': extracted,
            'suffix': extracted,
            'birthdate': extracted,  # Note: logic expects 'date_of_birth' in extracted usually, but we pass full extracted dict
            'birthplace': extracted,
            'zip_code': extracted,
            'civil_status': extracted,
            'nationality': extracted,
            'religion': extracted,
            'sex': extracted,
            'ssn': extracted,
            'emergency_contact_name': contact_details,
            'emergency_contact_phone': contact_details,
        }

        for field, target_dict in fields_map.items():
            val = serializer.validated_data.get(field)
            if val:
                target_dict[field] = val
        
        # Handle date_of_birth specifically since model expects it
        if serializer.validated_data.get('birthdate'):
             extracted['date_of_birth'] = serializer.validated_data.get('birthdate')

        patient, user, _ = _ensure_patient_from_didit(session_id, data, extracted, contact_details, status_value)

        face_enrolled = False
        face_enroll_error = None
        reference_image = None
        try:
            liveness_checks = data.get('liveness_checks') or []
            if liveness_checks:
                reference_image = liveness_checks[0].get('reference_image')
            if reference_image:
                FaceService.enroll_from_url(patient, reference_image)
                face_enrolled = True
        except Exception as exc:
            face_enroll_error = str(exc)

        if user and user.email:
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            subject = 'Set your LifeX password'
            body = f'Use this token to set your password:\nUID: {uid}\nToken: {token}'
            send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)

        audit_log(request, action='CREATE', resource_type='patient', resource_id=str(patient.id), patient=patient)
        return Response({
            'patient_id': str(patient.id),
            'user_id': str(user.id) if user else None,
            'face_enrolled': face_enrolled,
            'face_enroll_error': face_enroll_error,
        })
