from rest_framework import status, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiParameter
from accounts.permissions import IsITAdmin, IsRole
from accounts.models import User
from integrations.models import BlockchainRecord
from clinic.models import Visit
from integrations.blockchain import (
    submit_visit_to_blockchain,
    submit_visits_batch,
    verify_visit_integrity
)
from audit.utils import audit_log
from django.core.exceptions import ValidationError
import logging

logger = logging.getLogger(__name__)


class BlockchainRecordUpdateSerializer(serializers.Serializer):
    visit_id = serializers.UUIDField()
    tx_id = serializers.CharField()


class BlockchainSubmitSerializer(serializers.Serializer):
    visit_id = serializers.UUIDField()


class BlockchainBatchSubmitSerializer(serializers.Serializer):
    visit_ids = serializers.ListField(
        child=serializers.UUIDField(),
        max_length=100
    )


class BlockchainVerifySerializer(serializers.Serializer):
    visit_id = serializers.UUIDField()


class BlockchainRecordUpdateView(APIView):
    """
    Legacy endpoint for manually updating blockchain transaction ID
    """
    permission_classes = [IsITAdmin]
    serializer_class = BlockchainRecordUpdateSerializer

    @extend_schema(request=BlockchainRecordUpdateSerializer)
    def post(self, request):
        visit_id = request.data.get('visit_id')
        tx_id = request.data.get('tx_id')
        if not visit_id or not tx_id:
            return Response({'detail': 'visit_id and tx_id are required'}, status=status.HTTP_400_BAD_REQUEST)
        record = BlockchainRecord.objects.filter(visit_id=visit_id).first()
        if not record:
            return Response({'detail': 'Record not found'}, status=status.HTTP_404_NOT_FOUND)
        record.tx_id = tx_id
        record.save(update_fields=['tx_id'])
        audit_log(request, action='UPDATE', resource_type='blockchain', resource_id=str(record.visit_id))
        return Response({'detail': 'Blockchain record updated'})


class BlockchainSubmitView(APIView):
    """
    Submit a single visit to blockchain smart contract
    """
    permission_classes = [IsITAdmin]
    serializer_class = BlockchainSubmitSerializer

    @extend_schema(request=BlockchainSubmitSerializer)
    def post(self, request):
        visit_id = request.data.get('visit_id')
        
        if not visit_id:
            return Response(
                {'detail': 'visit_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            visit = Visit.objects.get(id=visit_id)
        except (ValidationError, ValueError):
            return Response(
                {'detail': 'Invalid visit_id format'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Visit.DoesNotExist:
            return Response(
                {'detail': 'Visit not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if visit is finalized
        if visit.status != Visit.Status.FINAL:
            return Response(
                {'detail': 'Only finalized visits can be submitted to blockchain'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            tx_hash = submit_visit_to_blockchain(visit)
            
            if tx_hash:
                audit_log(
                    request,
                    action='BLOCKCHAIN_SUBMIT',
                    resource_type='visit',
                    resource_id=str(visit.id),
                    patient=visit.patient,
                    visit=visit
                )
                
                return Response({
                    'detail': 'Visit submitted to blockchain',
                    'tx_hash': tx_hash,
                    'visit_id': str(visit.id)
                })
            else:
                return Response(
                    {'detail': 'Blockchain submission failed or disabled'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        except Exception as e:
            logger.error(f"Blockchain submission error: {e}")
            return Response(
                {'detail': f'Blockchain submission failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BlockchainBatchSubmitView(APIView):
    """
    Submit multiple visits to blockchain in a single transaction
    """
    permission_classes = [IsITAdmin]
    serializer_class = BlockchainBatchSubmitSerializer

    @extend_schema(request=BlockchainBatchSubmitSerializer)
    def post(self, request):
        visit_ids = request.data.get('visit_ids', [])
        
        if not visit_ids:
            return Response(
                {'detail': 'visit_ids array is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if len(visit_ids) > 100:
            return Response(
                {'detail': 'Maximum 100 visits per batch'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get visits
        visits = Visit.objects.filter(
            id__in=visit_ids,
            status=Visit.Status.FINAL
        )
        
        if not visits.exists():
            return Response(
                {'detail': 'No finalized visits found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            tx_hash = submit_visits_batch(list(visits))
            
            if tx_hash:
                audit_log(
                    request,
                    action='BLOCKCHAIN_BATCH_SUBMIT',
                    resource_type='visit',
                    resource_id=f'batch_{len(visits)}_visits'
                )
                
                return Response({
                    'detail': f'Batch of {len(visits)} visits submitted to blockchain',
                    'tx_hash': tx_hash,
                    'count': len(visits)
                })
            else:
                return Response(
                    {'detail': 'Blockchain submission failed or disabled'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        except Exception as e:
            logger.error(f"Batch blockchain submission error: {e}")
            return Response(
                {'detail': f'Blockchain submission failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BlockchainVerifyView(APIView):
    """
    Verify visit integrity against blockchain
    """
    permission_classes = [IsRole]
    allowed_roles = [User.Role.DOCTOR, User.Role.IT_ADMIN, User.Role.PATIENT]
    serializer_class = BlockchainVerifySerializer

    @extend_schema(
        request=BlockchainVerifySerializer,
        parameters=[
            OpenApiParameter(
                name='visit_id',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Visit ID to verify'
            )
        ]
    )
    def get(self, request):
        visit_id = request.query_params.get('visit_id')
        
        if not visit_id:
            return Response(
                {'detail': 'visit_id query parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            visit = Visit.objects.get(id=visit_id)
        except (ValidationError, ValueError):
            return Response(
                {'detail': 'Invalid visit_id format'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Visit.DoesNotExist:
            return Response(
                {'detail': 'Visit not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check permissions
        if request.user.role == User.Role.PATIENT:
            if visit.patient.user_id != request.user.id:
                return Response(
                    {'detail': 'You can only verify your own visits'},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        # Verify integrity
        result = verify_visit_integrity(visit)
        
        return Response(result)


class BlockchainRecordView(APIView):
    """
    Get blockchain record for a visit
    """
    permission_classes = [IsRole]
    allowed_roles = [User.Role.DOCTOR, User.Role.IT_ADMIN, User.Role.PATIENT]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='visit_id',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Visit ID'
            )
        ]
    )
    def get(self, request):
        visit_id = request.query_params.get('visit_id')
        
        if not visit_id:
            return Response(
                {'detail': 'visit_id query parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            visit = Visit.objects.get(id=visit_id)
        except (ValidationError, ValueError):
            return Response(
                {'detail': 'Invalid visit_id format'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Visit.DoesNotExist:
            return Response(
                {'detail': 'Visit not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check permissions
        if request.user.role == User.Role.PATIENT:
            if visit.patient.user_id != request.user.id:
                return Response(
                    {'detail': 'You can only view your own visit records'},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        # Get blockchain record
        record = BlockchainRecord.objects.filter(visit=visit).first()
        
        if not record:
            return Response(
                {'detail': 'No blockchain record found for this visit'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        return Response({
            'visit_id': str(record.visit_id),
            'payload_hash': record.payload_hash,
            'tx_id': record.tx_id,
            'recorded_at': record.recorded_at.isoformat(),
            'on_blockchain': bool(record.tx_id)
        })
