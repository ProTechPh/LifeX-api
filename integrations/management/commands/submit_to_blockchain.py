"""
Django management command to submit pending visits to blockchain
"""
from django.core.management.base import BaseCommand
from django.db.models import Q
from integrations.models import BlockchainRecord
from integrations.blockchain import submit_visits_batch
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Submit pending visit hashes to blockchain'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=50,
            help='Number of visits to submit per transaction (default: 50, max: 100)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be submitted without actually submitting'
        )

    def handle(self, *args, **options):
        batch_size = min(options['batch_size'], 100)
        dry_run = options['dry_run']

        # Get pending records (hash exists but no tx_id)
        pending_records = BlockchainRecord.objects.filter(
            Q(tx_id__isnull=True) | Q(tx_id='')
        ).select_related('visit')

        count = pending_records.count()

        if count == 0:
            self.stdout.write(self.style.SUCCESS('No pending visits to submit'))
            return

        self.stdout.write(f'Found {count} pending visit(s) to submit')

        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN - No actual submission'))
            for record in pending_records[:batch_size]:
                self.stdout.write(f'  - Visit {record.visit.id} (Hash: {record.payload_hash[:16]}...)')
            return

        # Submit in batches
        visits = [record.visit for record in pending_records[:batch_size]]

        try:
            tx_hash = submit_visits_batch(visits, max_batch_size=batch_size)
            
            if tx_hash:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully submitted {len(visits)} visit(s) to blockchain\n'
                        f'Transaction hash: {tx_hash}'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING('Blockchain submission returned no transaction hash')
                )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Failed to submit to blockchain: {str(e)}')
            )
            logger.error(f'Blockchain submission failed: {e}', exc_info=True)
