import uuid
from django.db import models


class BlockchainRecord(models.Model):
    visit = models.OneToOneField('clinic.Visit', on_delete=models.CASCADE)
    payload_hash = models.CharField(max_length=64)
    tx_id = models.CharField(max_length=128, null=True, blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)