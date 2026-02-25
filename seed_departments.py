
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lifex_api.settings')
django.setup()

from clinic.models import Department

departments = [
    {"name": "General Medicine", "description": "Primary healthcare and general consultations"},
    {"name": "Vaccination", "description": "Immunization and vaccine administration"},
    {"name": "Pediatrics", "description": "Child healthcare"},
    {"name": "Dental", "description": "Oral health and dental care"},
]

for dept_data in departments:
    dept, created = Department.objects.get_or_create(name=dept_data["name"], defaults={"description": dept_data["description"]})
    if created:
        print(f"Created department: {dept.name}")
    else:
        print(f"Department already exists: {dept.name}")
