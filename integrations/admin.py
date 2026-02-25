from django.contrib import admin
from .models import BlockchainRecord


@admin.register(BlockchainRecord)
class BlockchainRecordAdmin(admin.ModelAdmin):
    list_display = ('visit', 'payload_hash', 'tx_id', 'recorded_at')