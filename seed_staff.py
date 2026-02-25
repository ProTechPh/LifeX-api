import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lifex_api.settings')
django.setup()

from accounts.models import User

staff_users = [
    {'username': 'doctor', 'email': 'doctor@example.com', 'password': 'doctor', 'role': User.Role.DOCTOR},
    {'username': 'nurse', 'email': 'nurse@example.com', 'password': 'nurse', 'role': User.Role.NURSE},
    {'username': 'receptionist', 'email': 'receptionist@example.com', 'password': 'receptionist', 'role': User.Role.RECEPTIONIST},
]

def seed_staff():
    for staff in staff_users:
        if User.objects.filter(username=staff['username']).exists():
            print(f"User {staff['username']} already exists.")
        else:
            try:
                user = User.objects.create_user(
                    username=staff['username'],
                    email=staff['email'],
                    password=staff['password'],
                    role=staff['role'],
                    status=User.Status.ACTIVE
                )
                print(f"Successfully created user: {staff['username']} / {staff['password']} ({staff['role']})")
            except Exception as e:
                print(f"Error creating {staff['username']}: {e}")

if __name__ == '__main__':
    seed_staff()
