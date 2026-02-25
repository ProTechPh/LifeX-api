from rest_framework import status, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from lifex_api.serializers import EmptySerializer

from accounts.models import User
from accounts.permissions import IsRole
from audit.utils import audit_log
from clinic.models import QueueEntry, Vitals, DoctorProfile
from clinic.serializers import VitalsSerializer, QueueEntrySerializer
from clinic.services import allocate_queue_number


class AssignDoctorSerializer(serializers.Serializer):
    doctor_id = serializers.UUIDField()


class VitalsCreateView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.NURSE]
    serializer_class = VitalsSerializer

    @extend_schema(request=VitalsSerializer)
    def post(self, request):
        serializer = VitalsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        queue_entry = serializer.validated_data['queue_entry']
        if not queue_entry:
            return Response({'detail': 'Queue entry not found'}, status=status.HTTP_404_NOT_FOUND)
        vitals_data = dict(serializer.validated_data)
        vitals_data.pop('queue_entry', None)
        vitals, _ = Vitals.objects.update_or_create(
            queue_entry=queue_entry,
            defaults={
                **vitals_data,
                'nurse': request.user,
            },
        )
        queue_entry.status = QueueEntry.Status.READY_FOR_DOCTOR
        queue_entry.nurse = request.user
        queue_entry.save(update_fields=['status', 'nurse'])
        audit_log(request, action='UPDATE', resource_type='vitals', resource_id=str(vitals.id), patient=queue_entry.patient)
        return Response(VitalsSerializer(vitals).data, status=status.HTTP_201_CREATED)


class AssignDoctorView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.NURSE]
    serializer_class = AssignDoctorSerializer

    @extend_schema(request=AssignDoctorSerializer)
    def patch(self, request, queue_id):
        serializer = AssignDoctorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        doctor_id = serializer.validated_data['doctor_id']

        entry = QueueEntry.objects.filter(id=queue_id).first()
        if not entry:
            return Response({'detail': 'Queue entry not found'}, status=status.HTTP_404_NOT_FOUND)

        doctor = DoctorProfile.objects.filter(user_id=doctor_id).first()
        if not doctor:
            # Fallback for direct profile ID lookup if needed
            doctor = DoctorProfile.objects.filter(id=doctor_id).first()
            
        if not doctor:
            return Response({'detail': 'Doctor not found'}, status=status.HTTP_404_NOT_FOUND)

        entry.doctor = doctor
        # Re-allocate queue number for the specific doctor's queue
        entry.queue_number = allocate_queue_number(doctor)
        
        # Sync status if it was waiting for assignment
        update_fields = ['doctor', 'queue_number']
        if entry.status == QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT:
            entry.status = QueueEntry.Status.WAITING_NURSE
            update_fields.append('status')
            
        entry.save(update_fields=update_fields)
        
        audit_log(request, action='UPDATE', resource_type='queue_entry', resource_id=str(entry.id), patient=entry.patient)
        return Response(QueueEntrySerializer(entry).data)


class ReadyForDoctorView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.NURSE]
    serializer_class = EmptySerializer

    def patch(self, request, queue_id):
        entry = QueueEntry.objects.filter(id=queue_id).first()
        if not entry:
            return Response({'detail': 'Queue entry not found'}, status=status.HTTP_404_NOT_FOUND)
        entry.status = QueueEntry.Status.READY_FOR_DOCTOR
        entry.nurse = request.user
        entry.save(update_fields=['status', 'nurse'])
        audit_log(request, action='UPDATE', resource_type='queue_entry', resource_id=str(entry.id), patient=entry.patient)
        return Response(QueueEntrySerializer(entry).data)
