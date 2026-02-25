from django.utils import timezone
from rest_framework import status, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from lifex_api.serializers import EmptySerializer

from accounts.models import User
from accounts.permissions import IsRole
from audit.utils import audit_log
from clinic.models import DoctorProfile, QueueEntry, Department
from clinic.serializers import QueueEntrySerializer, DepartmentSerializer
from clinic.services import allocate_queue_number
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from accounts.serializers import UserSerializer


class AvailableDoctorListView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.NURSE, User.Role.RECEPTIONIST, User.Role.IT_ADMIN]

    def get(self, request):
        department_id = request.query_params.get('department_id')
        doctors = DoctorProfile.objects.filter(availability_status=DoctorProfile.Availability.AVAILABLE)
        
        if department_id:
            doctors = doctors.filter(department_id=department_id)
            
        doctor_users = User.objects.filter(doctorprofile__in=doctors)
        return Response(UserSerializer(doctor_users, many=True).data)


class QueueAddSerializer(serializers.Serializer):
    patient_id = serializers.UUIDField()
    doctor_id = serializers.UUIDField(required=False)
    department_id = serializers.UUIDField(required=False)


class QueueAssignNextSerializer(serializers.Serializer):
    doctor_id = serializers.UUIDField(required=False)


class QueueStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[QueueEntry.Status.NO_SHOW, QueueEntry.Status.SKIPPED])


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all().order_by('name')
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsRole()]
        return super().get_permissions()

    allowed_roles = [User.Role.IT_ADMIN]


class QueueAddView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.RECEPTIONIST]
    serializer_class = QueueAddSerializer

    @extend_schema(request=QueueAddSerializer)
    def post(self, request):
        patient_id = request.data.get('patient_id')
        doctor_id = request.data.get('doctor_id')
        department_id = request.data.get('department_id')

        if not patient_id:
            return Response({'detail': 'patient_id is required'}, status=status.HTTP_400_BAD_REQUEST)

        from patients.models import Patient
        patient = Patient.objects.filter(id=patient_id).first()
        if not patient:
            return Response({'detail': 'Patient not found'}, status=status.HTTP_404_NOT_FOUND)

        department = None
        if department_id:
            department = Department.objects.filter(id=department_id).first()
            if not department:
                return Response({'detail': 'Department not found'}, status=status.HTTP_404_NOT_FOUND)

        doctor = None
        queue_number = None
        status_value = QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT
        
        if doctor_id:
            doctor = DoctorProfile.objects.filter(id=doctor_id).first()
            if not doctor:
                return Response({'detail': 'Doctor not found'}, status=status.HTTP_404_NOT_FOUND)
            if doctor.availability_status != DoctorProfile.Availability.AVAILABLE:
                return Response({'detail': 'Doctor not available'}, status=status.HTTP_400_BAD_REQUEST)
            if department is None:
                department = doctor.department
            # Generate doctor-specific queue number
            queue_number = allocate_queue_number(doctor)
            status_value = QueueEntry.Status.WAITING_NURSE
        else:
            if department is None:
                return Response({'detail': 'department_id is required when doctor_id is not provided'}, status=status.HTTP_400_BAD_REQUEST)
            # Generate department-level queue number (before doctor assignment)
            from clinic.services import allocate_department_queue_number
            queue_number = allocate_department_queue_number(department)

        entry = QueueEntry.objects.create(
            patient=patient,
            department=department,
            doctor=doctor,
            queue_number=queue_number,
            status=status_value,
            assigned_by=request.user,
        )
        audit_log(request, action='QUEUE', resource_type='queue_entry', resource_id=str(entry.id), patient=patient)
        return Response(QueueEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class QueueAssignNextView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.RECEPTIONIST]
    serializer_class = QueueAssignNextSerializer

    @extend_schema(request=QueueAssignNextSerializer)
    def post(self, request):
        doctor_id = request.data.get('doctor_id')
        waiting = QueueEntry.objects.filter(status=QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT).order_by('created_at').first()
        if not waiting:
            return Response({'detail': 'No waiting patients'}, status=status.HTTP_404_NOT_FOUND)
        if doctor_id:
            doctor = DoctorProfile.objects.filter(id=doctor_id).first()
        else:
            doctor = DoctorProfile.objects.filter(availability_status=DoctorProfile.Availability.AVAILABLE).first()
        if not doctor:
            return Response({'detail': 'No available doctor'}, status=status.HTTP_400_BAD_REQUEST)
        queue_number = allocate_queue_number(doctor)
        waiting.doctor = doctor
        waiting.queue_number = queue_number
        waiting.status = QueueEntry.Status.WAITING_NURSE
        waiting.save(update_fields=['doctor', 'queue_number', 'status'])
        audit_log(request, action='QUEUE', resource_type='queue_entry', resource_id=str(waiting.id), patient=waiting.patient)
        return Response(QueueEntrySerializer(waiting).data)


class QueueDoctorListView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.RECEPTIONIST, User.Role.NURSE, User.Role.DOCTOR]
    serializer_class = EmptySerializer

    def get(self, request, doctor_id):
        # Look up doctor profile by user UUID or profile integer ID
        doctor = DoctorProfile.objects.filter(user_id=doctor_id).first()
        if not doctor:
            doctor = DoctorProfile.objects.filter(id=doctor_id).first()
            
        if not doctor:
            return Response({'detail': 'Doctor profile not found'}, status=status.HTTP_404_NOT_FOUND)

        if request.user.role == User.Role.DOCTOR:
            current_doctor = DoctorProfile.objects.filter(user=request.user).first()
            if not current_doctor or current_doctor.id != doctor.id:
                return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        
        entries = QueueEntry.objects.filter(doctor=doctor).exclude(
            status__in=[QueueEntry.Status.DONE, QueueEntry.Status.NO_SHOW, QueueEntry.Status.SKIPPED]
        ).order_by('created_at')
        return Response(QueueEntrySerializer(entries, many=True).data)


class MyDoctorQueueView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.DOCTOR]
    serializer_class = EmptySerializer

    def get(self, request):
        doctor = DoctorProfile.objects.filter(user=request.user).first()
        if not doctor:
            return Response({'detail': 'Doctor profile not found'}, status=status.HTTP_404_NOT_FOUND)
        
        entries = QueueEntry.objects.filter(doctor=doctor).exclude(
            status__in=[QueueEntry.Status.DONE, QueueEntry.Status.NO_SHOW, QueueEntry.Status.SKIPPED]
        ).order_by('created_at')
        return Response(QueueEntrySerializer(entries, many=True).data)


class QueueWaitingAssignmentView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.NURSE, User.Role.DOCTOR, User.Role.RECEPTIONIST]
    serializer_class = EmptySerializer

    def get(self, request):
        entries = QueueEntry.objects.filter(status=QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT).order_by('created_at')
        return Response(QueueEntrySerializer(entries, many=True).data)


class QueueStatusUpdateView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.RECEPTIONIST, User.Role.NURSE]
    serializer_class = QueueStatusUpdateSerializer

    @extend_schema(request=QueueStatusUpdateSerializer)
    def patch(self, request, queue_id):
        entry = QueueEntry.objects.filter(id=queue_id).first()
        if not entry:
            return Response({'detail': 'Queue entry not found'}, status=status.HTTP_404_NOT_FOUND)
        status_value = request.data.get('status')
        if status_value not in [QueueEntry.Status.NO_SHOW, QueueEntry.Status.SKIPPED]:
            return Response({'detail': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)
        entry.status = status_value
        entry.finished_at = timezone.now()
        entry.save(update_fields=['status', 'finished_at'])
        audit_log(request, action='UPDATE', resource_type='queue_entry', resource_id=str(entry.id), patient=entry.patient)
        return Response(QueueEntrySerializer(entry).data)


class QueueCallNextView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.NURSE]
    serializer_class = EmptySerializer

    def post(self, request, queue_id):
        entry = QueueEntry.objects.filter(id=queue_id).first()
        if not entry:
            return Response({'detail': 'Queue entry not found'}, status=status.HTTP_404_NOT_FOUND)
        entry.nurse = request.user
        if not entry.started_at:
            entry.started_at = timezone.now()
        entry.save(update_fields=['nurse', 'started_at'])
        audit_log(request, action='QUEUE', resource_type='queue_entry', resource_id=str(entry.id), patient=entry.patient)
        return Response(QueueEntrySerializer(entry).data)


class QueueMeView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.PATIENT]
    serializer_class = EmptySerializer

    def get(self, request):
        from patients.models import Patient
        patient = Patient.objects.filter(user=request.user).first()
        if not patient:
            return Response({'detail': 'Patient not found'}, status=status.HTTP_404_NOT_FOUND)
        entry = QueueEntry.objects.filter(patient=patient).exclude(
            status__in=[QueueEntry.Status.DONE, QueueEntry.Status.NO_SHOW, QueueEntry.Status.SKIPPED]
        ).order_by('-created_at').first()
        if not entry:
            return Response({'detail': 'No active queue entry'}, status=status.HTTP_404_NOT_FOUND)
        
        # Calculate people ahead in the same department
        people_ahead = QueueEntry.objects.filter(
            department=entry.department,
            created_at__lt=entry.created_at,
            status__in=[
                QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT,
                QueueEntry.Status.WAITING_NURSE,
                QueueEntry.Status.READY_FOR_DOCTOR
            ]
        ).count()
        
        data = QueueEntrySerializer(entry).data
        data['people_ahead'] = people_ahead
        return Response(data)


class DashboardStatsView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.RECEPTIONIST, User.Role.IT_ADMIN]
    serializer_class = EmptySerializer

    def get(self, request):
        # 1. Department Queue Capacity (Active entries per department)
        # Active = NOT Done, NoShow, Skipped
        active_statuses = [
            QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT,
            QueueEntry.Status.WAITING_NURSE,
            QueueEntry.Status.READY_FOR_DOCTOR,
            QueueEntry.Status.IN_CONSULTATION
        ]
        
        departments = Department.objects.all()
        queue_stats = []
        for dept in departments:
            count = QueueEntry.objects.filter(
                department=dept,
                status__in=active_statuses
            ).count()
            queue_stats.append({
                'id': str(dept.id),
                'name': dept.name,
                'count': count
            })

        # 2. Active Doctors
        five_minutes_ago = timezone.now() - timezone.timedelta(minutes=5)
        
        active_doctors = DoctorProfile.objects.filter(
            availability_status__in=[
                DoctorProfile.Availability.AVAILABLE,
                DoctorProfile.Availability.IN_CONSULTATION
            ],
            user__last_activity__gte=five_minutes_ago
        ).count()
        total_doctors = DoctorProfile.objects.count()

        # 3. Active Nurses
        active_nurses = User.objects.filter(
            role=User.Role.NURSE,
            is_active=True,
            last_activity__gte=five_minutes_ago
        ).count()
        total_nurses = User.objects.filter(role=User.Role.NURSE, is_active=True).count()

        return Response({
            'queue_stats': queue_stats,
            'active_doctors': active_doctors,
            'total_doctors': total_doctors,
            'active_nurses': active_nurses,
            'total_nurses': total_nurses
        })
