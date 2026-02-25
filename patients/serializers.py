from rest_framework import serializers
from patients.models import Patient, FaceEnrollment


class PatientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patient
        fields = [
            'id', 'full_name', 'birthdate', 'phone', 'email', 'address',
            'sex', 'eye_color', 'allergies', 'weight', 'height', 'religion',
            'didit_verified', 'didit_status', 'didit_session_id', 'didit_session_number',
            'didit_verified_at', 'didit_extracted_first_name', 'didit_extracted_last_name',
            'didit_extracted_dob',
        ]
        read_only_fields = ['id', 'didit_verified', 'didit_status', 'didit_session_id', 'didit_session_number', 'didit_verified_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return data
        role = request.user.role
        # Patient should only see limited fields
        if role == 'patient':
            allowed = {
                'id', 'full_name', 'birthdate', 'phone', 'email', 'address',
                'sex', 'eye_color', 'weight', 'height', 'religion',
                'didit_verified', 'didit_status'
            }
            return {k: v for k, v in data.items() if k in allowed}
        # Receptionist/Nurse/Doctor can see more, but not raw ID number
        return data


class PatientSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patient
        fields = [
            'id', 'full_name', 'birthdate', 'phone', 'email', 'didit_verified', 'didit_status',
            'address', 'zip_code', 'sex', 'civil_status', 'nationality',
            'emergency_contact_name', 'emergency_contact_phone',
            'middle_name', 'suffix', 'religion', 'birthplace', 'weight', 'height', 'eye_color'
        ]


class FaceEnrollSerializer(serializers.Serializer):
    patient_id = serializers.UUIDField(required=False)
    images = serializers.ListField(child=serializers.CharField(), min_length=1, max_length=3)


class RegistrationCompleteSerializer(serializers.Serializer):
    session_id = serializers.CharField()
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    username = serializers.CharField(required=False, allow_blank=True)

    # Extended Demographics
    first_name = serializers.CharField(required=False, allow_blank=True)
    middle_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)
    suffix = serializers.CharField(required=False, allow_blank=True)
    birthdate = serializers.DateField(required=False)
    birthplace = serializers.CharField(required=False, allow_blank=True)
    zip_code = serializers.CharField(required=False, allow_blank=True)
    civil_status = serializers.CharField(required=False, allow_blank=True)
    nationality = serializers.CharField(required=False, allow_blank=True)
    religion = serializers.CharField(required=False, allow_blank=True)
    sex = serializers.CharField(required=False, allow_blank=True)
    
    # Emergency Contact
    emergency_contact_name = serializers.CharField(required=False, allow_blank=True)
    emergency_contact_phone = serializers.CharField(required=False, allow_blank=True)

    # Secure
    ssn = serializers.CharField(required=False, allow_blank=True)


class PatientHistoryRequestSerializer(serializers.Serializer):
    pass