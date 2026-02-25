from rest_framework import serializers
from clinic.models import DoctorProfile, QueueEntry, Vitals, Visit, Department


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ['id', 'name', 'description']


class DoctorProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = DoctorProfile
        fields = ['id', 'user', 'specialization', 'department', 'availability_status']


class QueueEntrySerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.user.username', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    people_ahead = serializers.IntegerField(read_only=True, required=False)
    visit_id = serializers.UUIDField(source='visit.id', read_only=True)

    class Meta:
        model = QueueEntry
        fields = [
            'id', 'patient', 'patient_name', 'department', 'department_name', 
            'doctor', 'doctor_name', 'queue_number', 'status',
            'assigned_by', 'nurse', 'created_at', 'started_at', 'finished_at',
            'people_ahead', 'visit_id'
        ]
        read_only_fields = ['id', 'created_at', 'started_at', 'finished_at']


class VitalsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vitals
        fields = [
            'queue_entry', 'bp_systolic', 'bp_diastolic', 'temp_c', 'weight_kg', 'height_cm',
            'pulse', 'resp_rate', 'spo2', 'triage_level', 'nursing_notes'
        ]


class VisitReadSerializer(serializers.ModelSerializer):
    from patients.serializers import PatientSerializer
    patient = PatientSerializer(read_only=True)
    vitals = VitalsSerializer(source='queue_entry.vitals', read_only=True)
    doctor_name = serializers.CharField(source='doctor.user.username', read_only=True)

    class Meta:
        model = Visit
        fields = [
            'id', 'patient', 'doctor', 'doctor_name', 'vitals', 'complaint', 'diagnosis', 'doctor_notes',
            'prescription_text', 'lab_request', 'status', 'created_at', 'finalized_at'
        ]


class VisitSummarySerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source='doctor.user.username', read_only=True)

    class Meta:
        model = Visit
        fields = ['id', 'patient', 'doctor', 'doctor_name', 'complaint', 'status', 'created_at', 'finalized_at']


class VisitUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Visit
        fields = ['complaint', 'diagnosis', 'doctor_notes', 'prescription_text', 'lab_request']