from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Q
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes
from lifex_api.serializers import EmptySerializer

from accounts.models import User
from audit.utils import audit_log
from patients.models import Patient
from patients.serializers import PatientSerializer, PatientSearchSerializer, FaceEnrollSerializer
from patients.permissions import IsNotITAdmin, IsReceptionistOrNurseOrDoctor, IsPatientOrClinical
from patients.face import FaceService
from clinic.serializers import VisitReadSerializer, VisitSummarySerializer
from clinic.models import Visit


class PatientDetailView(APIView):
    permission_classes = [IsNotITAdmin, IsPatientOrClinical]
    serializer_class = EmptySerializer

    def get(self, request, patient_id):
        patient = Patient.objects.filter(id=patient_id).first()
        if not patient:
            return Response({'detail': 'Patient not found'}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role == User.Role.PATIENT and patient.user_id != request.user.id:
            return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        request.audit_action = 'VIEW'
        request.audit_resource_type = 'patient'
        request.audit_resource_id = str(patient.id)
        request.audit_patient = patient
        return Response(PatientSerializer(patient, context={'request': request}).data)


class PatientMeView(APIView):
    permission_classes = [IsNotITAdmin]
    serializer_class = EmptySerializer

    def get(self, request):
        if request.user.role != User.Role.PATIENT:
            return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        patient = Patient.objects.filter(user=request.user).first()
        if not patient:
            return Response({'detail': 'Patient not found'}, status=status.HTTP_404_NOT_FOUND)
        request.audit_action = 'VIEW'
        request.audit_resource_type = 'patient'
        request.audit_resource_id = str(patient.id)
        request.audit_patient = patient
        return Response(PatientSerializer(patient, context={'request': request}).data)


from rest_framework import generics
from rest_framework.pagination import PageNumberPagination

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100

class PatientSearchView(generics.ListAPIView):
    permission_classes = [IsNotITAdmin, IsReceptionistOrNurseOrDoctor]
    serializer_class = PatientSearchSerializer
    pagination_class = StandardResultsSetPagination

    @extend_schema(parameters=[OpenApiParameter('q', OpenApiTypes.STR, required=False)])
    def get_queryset(self):
        q = self.request.query_params.get('query', '') or self.request.query_params.get('q', '')
        qs = Patient.objects.all().order_by('-created_at')
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(phone__icontains=q) | Q(email__icontains=q) | Q(id__icontains=q))
        return qs


class PatientHistoryView(APIView):
    permission_classes = [IsNotITAdmin, IsPatientOrClinical]
    serializer_class = EmptySerializer

    def get(self, request, patient_id):
        patient = Patient.objects.filter(id=patient_id).first()
        if not patient:
            return Response({'detail': 'Patient not found'}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role == User.Role.PATIENT and patient.user_id != request.user.id:
            return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        visits = Visit.objects.filter(patient=patient).order_by('-created_at')
        if request.user.role == User.Role.RECEPTIONIST:
            serializer = VisitSummarySerializer(visits, many=True)
        else:
            serializer = VisitReadSerializer(visits, many=True)
        request.audit_action = 'VIEW'
        request.audit_resource_type = 'visit_history'
        request.audit_resource_id = str(patient.id)
        request.audit_patient = patient
        return Response(serializer.data)


class FaceEnrollView(APIView):
    permission_classes = [IsNotITAdmin]
    serializer_class = FaceEnrollSerializer

    @extend_schema(request=FaceEnrollSerializer)
    def post(self, request):
        serializer = FaceEnrollSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        patient_id = serializer.validated_data.get('patient_id')
        if request.user.role == User.Role.PATIENT:
            patient = Patient.objects.filter(user=request.user).first()
        else:
            if request.user.role not in [User.Role.RECEPTIONIST, User.Role.DOCTOR, User.Role.NURSE]:
                return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
            patient = Patient.objects.filter(id=patient_id).first()
        if not patient:
            return Response({'detail': 'Patient not found'}, status=status.HTTP_404_NOT_FOUND)
        enrollment = FaceService.enroll(patient, serializer.validated_data['images'])
        audit_log(request, action='UPDATE', resource_type='face_enroll', resource_id=str(patient.id), patient=patient)
        return Response({'detail': 'Face enrollment updated', 'patient_id': str(patient.id)})
