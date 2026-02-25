from django.core.management.base import BaseCommand
from django.db import transaction
from accounts.models import User
from patients.models import Patient

class Command(BaseCommand):
    help = 'Deletes a user and their associated patient data by email.'

    def add_arguments(self, parser):
        parser.add_argument('email', type=str, help='The email of the user to delete')

    def handle(self, *args, **options):
        email = options['email']
        
        try:
            with transaction.atomic():
                user = User.objects.filter(email=email).first()
                if not user:
                    self.stdout.write(self.style.WARNING(f'User with email "{email}" not found.'))
                    return

                self.stdout.write(f'Found user: {user.username} (ID: {user.id})')
                
                # Check for associated patient
                patient = Patient.objects.filter(user=user).first()
                if patient:
                    self.stdout.write(f'Found associated patient: {patient.full_name} (ID: {patient.id})')
                    # Explicitly mention deletion of related data if needed, but CASCADE usually handles it.
                    # Start deletion
                    full_name = patient.full_name
                    patient.delete()
                    self.stdout.write(self.style.SUCCESS(f'Successfully deleted patient: {full_name}'))
                else:
                    self.stdout.write(self.style.WARNING(f'No patient record found for user "{user.username}"'))

                # Delete user
                username = user.username
                user.delete()
                self.stdout.write(self.style.SUCCESS(f'Successfully deleted user: {username}'))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error occurred: {str(e)}'))
