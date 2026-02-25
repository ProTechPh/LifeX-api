"""
Django management command to verify visit integrity against blockchain
"""
from django.core.management.base import BaseCommand
from clinic.models import Visit
from integrations.blockchain import verify_visit_integrity
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Verify visit record integrity against blockchain'

    def add_arguments(self, parser):
        parser.add_argument(
            '--visit-id',
            type=str,
            help='Specific visit ID to verify'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Verify all finalized visits'
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=100,
            help='Maximum number of visits to verify (default: 100)'
        )

    def handle(self, *args, **options):
        visit_id = options.get('visit_id')
        verify_all = options.get('all')
        limit = options.get('limit')

        if visit_id:
            # Verify specific visit
            try:
                visit = Visit.objects.get(id=visit_id)
                self.verify_single_visit(visit)
            except Visit.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Visit {visit_id} not found'))
        
        elif verify_all:
            # Verify all finalized visits
            visits = Visit.objects.filter(status=Visit.Status.FINAL)[:limit]
            count = visits.count()
            
            self.stdout.write(f'Verifying {count} finalized visit(s)...\n')
            
            valid_count = 0
            invalid_count = 0
            
            for visit in visits:
                result = verify_visit_integrity(visit)
                
                if result['is_valid']:
                    valid_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Visit {visit.id}: Valid')
                    )
                else:
                    invalid_count += 1
                    self.stdout.write(
                        self.style.ERROR(
                            f'✗ Visit {visit.id}: Invalid - {result.get("error", "Unknown error")}'
                        )
                    )
            
            self.stdout.write(f'\nSummary:')
            self.stdout.write(f'  Valid: {valid_count}')
            self.stdout.write(f'  Invalid: {invalid_count}')
        
        else:
            self.stdout.write(
                self.style.WARNING('Please specify --visit-id or --all')
            )

    def verify_single_visit(self, visit):
        """Verify a single visit and display detailed results"""
        self.stdout.write(f'Verifying visit {visit.id}...\n')
        
        result = verify_visit_integrity(visit)
        
        self.stdout.write(f'Visit ID: {result["visit_id"]}')
        self.stdout.write(f'Local hash exists: {result["local_hash_exists"]}')
        
        if result['local_hash']:
            self.stdout.write(f'Local hash: {result["local_hash"]}')
        
        if result['tx_id']:
            self.stdout.write(f'Transaction ID: {result["tx_id"]}')
        
        self.stdout.write(f'Blockchain exists: {result["blockchain_exists"]}')
        
        if result['blockchain_hash']:
            self.stdout.write(f'Blockchain hash: {result["blockchain_hash"]}')
        
        self.stdout.write(f'Hashes match: {result["hashes_match"]}')
        
        if result['is_valid']:
            self.stdout.write(self.style.SUCCESS('\n✓ Visit record is VALID'))
        else:
            self.stdout.write(
                self.style.ERROR(
                    f'\n✗ Visit record is INVALID\nError: {result.get("error", "Unknown error")}'
                )
            )
