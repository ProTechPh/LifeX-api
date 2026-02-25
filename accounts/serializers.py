from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_decode
from accounts.models import User


class LoginSerializer(serializers.Serializer):
    username_or_email = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        username_or_email = attrs.get('username_or_email')
        password = attrs.get('password')

        user = authenticate(username=username_or_email, password=password)
        if user is None:
            try:
                user_obj = User.objects.get(email=username_or_email)
            except User.DoesNotExist:
                raise serializers.ValidationError('Invalid credentials')
            user = authenticate(username=user_obj.username, password=password)

        if user is None:
            raise serializers.ValidationError('Invalid credentials')
        if not user.is_active or user.status == User.Status.SUSPENDED:
            raise serializers.ValidationError('User is inactive')
        attrs['user'] = user
        return attrs


class FaceLoginSerializer(serializers.Serializer):
    frames = serializers.ListField(child=serializers.CharField(), min_length=3, max_length=3)
    challenge_token = serializers.CharField(required=True)


class IDScanLoginSerializer(serializers.Serializer):
    session_id = serializers.CharField(required=True, max_length=64)

    def validate_session_id(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError('session_id is required')
        return value.strip()


class SetPasswordSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        try:
            uid = urlsafe_base64_decode(attrs['uid']).decode()
            user = User.objects.get(pk=uid)
        except (ValueError, User.DoesNotExist, TypeError):
            raise serializers.ValidationError('Invalid token')
        if not default_token_generator.check_token(user, attrs['token']):
            raise serializers.ValidationError('Invalid token')
        attrs['user'] = user
        return attrs


class SendSetPasswordSerializer(serializers.Serializer):
    user_id = serializers.UUIDField(required=False)
    email = serializers.EmailField(required=False)

    def validate(self, attrs):
        if not attrs.get('user_id') and not attrs.get('email'):
            raise serializers.ValidationError('user_id or email is required')
        return attrs


class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()
    patient_id = serializers.SerializerMethodField()
    department_id = serializers.SerializerMethodField()
    department_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role', 'status', 'is_active', 'date_joined', 'full_name', 'patient_id', 'department_id', 'department_name']
        read_only_fields = ['id', 'date_joined', 'full_name', 'patient_id', 'department_name']

    def get_role(self, obj):
        return obj.role
    
    def get_full_name(self, obj):
        """Return patient's full name if user is a patient, otherwise username"""
        try:
            if obj.role == User.Role.PATIENT and hasattr(obj, 'patient'):
                return obj.patient.full_name
        except Exception:
            pass
        return obj.username
    
    def get_patient_id(self, obj):
        """Return patient ID if user is a patient"""
        try:
            if obj.role == User.Role.PATIENT and hasattr(obj, 'patient'):
                return str(obj.patient.id)
        except Exception:
            pass
        return None

    def get_department_id(self, obj):
        """Return department ID if user is a doctor"""
        try:
            if obj.role == User.Role.DOCTOR and hasattr(obj, 'doctorprofile'):
                return str(obj.doctorprofile.department_id) if obj.doctorprofile.department_id else None
        except Exception:
            pass
        return None

    def get_department_name(self, obj):
        """Return department name if user is a doctor"""
        try:
            if obj.role == User.Role.DOCTOR and hasattr(obj, 'doctorprofile') and obj.doctorprofile.department:
                return obj.doctorprofile.department.name
        except Exception:
            pass
        return None


class RoleUpdateSerializer(serializers.ModelSerializer):
    role = serializers.CharField(required=False)
    department_id = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    class Meta:
        model = User
        fields = ['role', 'status', 'is_active', 'department_id']

    def validate_role(self, value):
        if value:
            return value.lower()
        return value

    def validate_department_id(self, value):
        if not value or value == '':
            return None
        try:
            import uuid
            return uuid.UUID(value)
        except (ValueError, TypeError):
            raise serializers.ValidationError('Invalid department UUID')
