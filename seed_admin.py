import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lifex_api.settings')
django.setup()

from accounts.models import User

def seed_admin():
    if User.objects.filter(role=User.Role.IT_ADMIN).exists():
        print("Admin user already exists.")
        for user in User.objects.filter(role=User.Role.IT_ADMIN):
            print(f"Found admin: {user.username} (user ID: {user.id})")
    else:
        print("No admin user found. Creating default admin...")
        try:
            User.objects.create_superuser('admin', 'admin@example.com', 'admin')
            print("Successfully created admin user: 'admin' / 'admin'")
        except Exception as e:
            print(f"Error creating admin: {e}")

if __name__ == '__main__':
    seed_admin()
