from django.urls import path
from integrations.views import (
    BlockchainRecordUpdateView,
    BlockchainSubmitView,
    BlockchainBatchSubmitView,
    BlockchainVerifyView,
    BlockchainRecordView
)

urlpatterns = [
    # Legacy endpoint for manual tx_id update
    path('record-visit-hash', BlockchainRecordUpdateView.as_view(), name='blockchain_record'),
    
    # New blockchain endpoints
    path('submit', BlockchainSubmitView.as_view(), name='blockchain_submit'),
    path('submit-batch', BlockchainBatchSubmitView.as_view(), name='blockchain_submit_batch'),
    path('verify', BlockchainVerifyView.as_view(), name='blockchain_verify'),
    path('record', BlockchainRecordView.as_view(), name='blockchain_record_get'),
]
