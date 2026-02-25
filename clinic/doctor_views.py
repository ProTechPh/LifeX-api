from django.utils import timezone
from rest_framework import status, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from lifex_api.serializers import EmptySerializer

from accounts.models import User
from accounts.permissions import IsRole
from audit.utils import audit_log
from clinic.models import QueueEntry, Visit, DoctorProfile
from clinic.serializers import VisitReadSerializer, VisitUpdateSerializer, VisitSummarySerializer
from integrations.blockchain import record_visit_hash


class VisitStartSerializer(serializers.Serializer):
    queue_id = serializers.UUIDField()


class VisitStartView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.DOCTOR]
    serializer_class = VisitStartSerializer

    @extend_schema(request=VisitStartSerializer)
    def post(self, request):
        queue_id = request.data.get('queue_id')
        if not queue_id:
            return Response({'detail': 'queue_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        entry = QueueEntry.objects.filter(id=queue_id).first()
        if not entry:
            return Response({'detail': 'Queue entry not found'}, status=status.HTTP_404_NOT_FOUND)
        
        doctor = DoctorProfile.objects.filter(user=request.user).first()
        if not doctor:
            return Response({'detail': 'Doctor profile not found'}, status=status.HTTP_404_NOT_FOUND)

        if entry.doctor_id and entry.doctor_id != doctor.id:
            return Response({'detail': f'This patient is assigned to a different doctor ({entry.doctor.user.username})'}, status=status.HTTP_403_FORBIDDEN)
        
        # Broaden allowed statuses to include those who just got assigned but status hasn't updated
        allowed_statuses = [
            QueueEntry.Status.READY_FOR_DOCTOR,
            QueueEntry.Status.WAITING_NURSE,
            QueueEntry.Status.IN_CONSULTATION,
            QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT
        ]
        
        if entry.status not in allowed_statuses:
            return Response({'detail': f'Cannot start visit: patient is in status "{entry.status}"'}, status=status.HTTP_400_BAD_REQUEST)

        # Get or create the visit
        visit, created = Visit.objects.get_or_create(
            queue_entry=entry,
            defaults={'patient': entry.patient, 'doctor': doctor},
        )
        
        if not created and visit.doctor_id != doctor.id:
             return Response({'detail': 'This visit was already started by another doctor.'}, status=status.HTTP_403_FORBIDDEN)

        # Update entry status if not already IN_CONSULTATION
        if entry.status != QueueEntry.Status.IN_CONSULTATION:
            entry.status = QueueEntry.Status.IN_CONSULTATION
            entry.started_at = timezone.now() if not entry.started_at else entry.started_at
            entry.doctor = doctor # Ensure doctor is assigned if it was WAITING_NURSE
            entry.save(update_fields=['status', 'started_at', 'doctor'])
        
        # Update doctor status
        if doctor.availability_status != DoctorProfile.Availability.IN_CONSULTATION:
            doctor.availability_status = DoctorProfile.Availability.IN_CONSULTATION
            doctor.save(update_fields=['availability_status'])
            
        audit_log(request, action='UPDATE', resource_type='visit', resource_id=str(visit.id), patient=entry.patient, visit=visit)
        return Response(VisitReadSerializer(visit).data)


class VisitFinalizeView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.DOCTOR]
    serializer_class = EmptySerializer

    def post(self, request, visit_id):
        visit = Visit.objects.filter(id=visit_id).first()
        if not visit:
            return Response({'detail': 'Visit not found'}, status=status.HTTP_404_NOT_FOUND)
        doctor = DoctorProfile.objects.filter(user=request.user).first()
        if not doctor or visit.doctor_id != doctor.id:
            return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        visit.status = Visit.Status.FINAL
        visit.finalized_at = timezone.now()
        visit.save(update_fields=['status', 'finalized_at'])

        entry = visit.queue_entry
        entry.status = QueueEntry.Status.DONE
        entry.finished_at = timezone.now()
        entry.save(update_fields=['status', 'finished_at'])

        doctor.availability_status = DoctorProfile.Availability.AVAILABLE
        doctor.save(update_fields=['availability_status'])

        record_visit_hash(visit)
        audit_log(request, action='UPDATE', resource_type='visit', resource_id=str(visit.id), patient=visit.patient, visit=visit)
        return Response(VisitReadSerializer(visit).data)


class VisitDetailView(APIView):
    permission_classes = [IsRole]
    allowed_roles = [User.Role.PATIENT, User.Role.RECEPTIONIST, User.Role.NURSE, User.Role.DOCTOR]
    serializer_class = VisitUpdateSerializer

    def get(self, request, visit_id):
        visit = Visit.objects.filter(id=visit_id).first()
        if not visit:
            return Response({'detail': 'Visit not found'}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role == User.Role.PATIENT and visit.patient.user_id != request.user.id:
            return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        if request.user.role == User.Role.RECEPTIONIST:
            serializer = VisitSummarySerializer(visit)
        else:
            serializer = VisitReadSerializer(visit)
        audit_log(request, action='VIEW', resource_type='visit', resource_id=str(visit.id), patient=visit.patient, visit=visit)
        return Response(serializer.data)

    @extend_schema(request=VisitUpdateSerializer)
    def patch(self, request, visit_id):
        if request.user.role != User.Role.DOCTOR:
            return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        visit = Visit.objects.filter(id=visit_id).first()
        if not visit:
            return Response({'detail': 'Visit not found'}, status=status.HTTP_404_NOT_FOUND)
        doctor = DoctorProfile.objects.filter(user=request.user).first()
        if not doctor or visit.doctor_id != doctor.id:
            return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        serializer = VisitUpdateSerializer(visit, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        audit_log(request, action='UPDATE', resource_type='visit', resource_id=str(visit.id), patient=visit.patient, visit=visit)
        return Response(VisitReadSerializer(visit).data)
