from datetime import timedelta
from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode

from django.utils.encoding import force_bytes
from django.utils import timezone
from rest_framework import status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema
from lifex_api.serializers import EmptySerializer

from accounts.serializers import LoginSerializer, FaceLoginSerializer, IDScanLoginSerializer, SetPasswordSerializer, SendSetPasswordSerializer, UserSerializer, RoleUpdateSerializer
from accounts.models import User
from accounts.permissions import IsITAdmin, IsRole
from audit.utils import audit_log
from patients.face import FaceService
from patients.id_scan import IDScanService


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserSerializer

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    @extend_schema(request=UserSerializer)
    def patch(self, request):
        """Allow updating user profile (e.g. email)"""
        user = request.user
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        # Ensure only allowed fields are updated if needed, but UserSerializer typically handles basic fields.
        # UserSerializer might not include email as writable if it's unique/etc. Let's check.
        # Assuming UserSerializer fields are standard.
        serializer.save()
        audit_log(request, action='UPDATE', resource_type='user', resource_id=str(user.id))
        return Response(UserSerializer(user).data)


class LoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    @extend_schema(request=LoginSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        audit_log(request, action='LOGIN', resource_type='auth', resource_id=str(user.id))
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        })




class FaceLoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = FaceLoginSerializer

    @extend_schema(request=FaceLoginSerializer)
    def post(self, request):
        result = FaceService.handle_face_login(request)
        if 'error' in result:
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        user = result.pop('user')
        refresh = RefreshToken.for_user(user)
        audit_log(request, action='LOGIN', resource_type='auth', resource_id=str(user.id))
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            **result,
        })


class FaceChallengeView(APIView):
    permission_classes = [AllowAny]
    serializer_class = EmptySerializer

    @extend_schema(request=None)
    def post(self, request):
        return Response(FaceService.issue_challenge())


class IDScanInitiateView(APIView):
    permission_classes = [AllowAny]
    serializer_class = EmptySerializer

    @extend_schema(request=None)
    def post(self, request):
        """
        Initiate ID scan login by creating a Didit verification session.
        Returns session URL for user to complete ID verification.
        """
        try:
            result = IDScanService.initiate_login()
            return Response(result)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class IDScanLoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = IDScanLoginSerializer

    @extend_schema(request=IDScanLoginSerializer)
    def post(self, request):
        """
        Complete ID scan login by verifying Didit session and matching patient.
        Returns JWT tokens if successful.
        """
        serializer = IDScanLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session_id = serializer.validated_data['session_id']
        
        result = IDScanService.verify_and_match(session_id)
        
        user = result.pop('user')
        refresh = RefreshToken.for_user(user)
        audit_log(request, action='LOGIN', resource_type='auth_id_scan', resource_id=str(user.id))
        
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            **result,
        })


class SetPasswordView(APIView):
    permission_classes = [AllowAny]
    serializer_class = SetPasswordSerializer

    @extend_schema(request=SetPasswordSerializer)
    def post(self, request):
        serializer = SetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])
        return Response({'detail': 'Password set successfully'})


class SendSetPasswordView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.RECEPTIONIST, User.Role.IT_ADMIN]
    serializer_class = SendSetPasswordSerializer

    @extend_schema(request=SendSetPasswordSerializer)
    def post(self, request):
        serializer = SendSetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = None
        if serializer.validated_data.get('user_id'):
            user = User.objects.filter(id=serializer.validated_data['user_id']).first()
        elif serializer.validated_data.get('email'):
            user = User.objects.filter(email=serializer.validated_data['email']).first()
        if not user or not user.email:
            return Response({'detail': 'User not found or missing email'}, status=status.HTTP_404_NOT_FOUND)
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        subject = 'Set your LifeX password'
        body = f'Use this token to set your password:\nUID: {uid}\nToken: {token}'
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
        audit_log(request, action='CREATE', resource_type='set_password', resource_id=str(user.id))
        return Response({'detail': 'Set password email sent'})


class AdminUserListView(APIView):
    permission_classes = [IsITAdmin]

    def get(self, request):
        users = User.objects.all().order_by('date_joined')
        return Response(UserSerializer(users, many=True).data)


class AdminUserRoleUpdateView(APIView):
    permission_classes = [IsITAdmin]

    @extend_schema(request=RoleUpdateSerializer)
    def patch(self, request, user_id):
        user = User.objects.filter(id=user_id).first()
        if not user:
            return Response({'detail': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = RoleUpdateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        
        # Handle department update if provided and user is a doctor
        department_id = serializer.validated_data.pop('department_id', None)
        serializer.save()

        if user.role == User.Role.DOCTOR:
            from clinic.models import DoctorProfile, Department
            profile, _ = DoctorProfile.objects.get_or_create(user=user)
            if department_id:
                department = Department.objects.filter(id=department_id).first()
                profile.department = department
            else:
                profile.department = None
            profile.save(update_fields=['department'])

        audit_log(request, action='UPDATE', resource_type='user', resource_id=str(user.id))
        return Response(UserSerializer(user).data)


class AuditLogListView(APIView):
    permission_classes = [IsITAdmin]

    def get(self, request):
        from audit.models import AuditLog
        logs = AuditLog.objects.select_related('user').all().order_by('-created_at')[:500]
        data = [
            {
                'id': str(log.id),
                'user_id': str(log.user_id) if log.user_id else None,
                'user_email': log.user.email if log.user else 'System/Guest',  # Added user_email
                'action': log.action,
                'resource_type': log.resource_type,
                'resource_id': log.resource_id,
                'patient_id': str(log.patient_id) if log.patient_id else None,
                'visit_id': str(log.visit_id) if log.visit_id else None,
                'ip_address': log.ip_address,
                'user_agent': log.user_agent,
                'timestamp': log.created_at,  # Changed created_at to timestamp to match frontend
            }
            for log in logs
        ]
        return Response(data)


class AdminStatsView(APIView):
    permission_classes = [IsITAdmin]

    def get(self, request):
        from audit.models import AuditLog
        from patients.models import Patient
        
        # Active Users
        active_users = User.objects.filter(status=User.Status.ACTIVE).count()
        
        # Security Events (Last 24 hours)
        last_24h = timezone.now() - timedelta(hours=24)
        security_events = AuditLog.objects.filter(created_at__gte=last_24h).count()
        
        # Total Patients (replacing Uptime)
        total_patients = Patient.objects.count()
        
        return Response({
            'active_users': active_users,
            'security_events': security_events,
            'total_patients': total_patients
        })
