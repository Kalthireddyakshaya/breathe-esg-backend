import sys
import django
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth.models import User

# 1. Force-create the 'analyst' user as soon as the server starts
try:
    # Ensure all Django apps are loaded before querying the database
    django.setup()
    
    # If the analyst user already exists, delete it to prevent duplicates or password mismatches
    if User.objects.filter(username='analyst').exists():
        User.objects.filter(username='analyst').delete()
    
    # Create the fresh superuser with the exact credentials
    User.objects.create_superuser('analyst', 'test@test.com', 'demo1234')
    print("====================================================")
    print("=== DEMO SUPERUSER 'analyst' CREATED SUCCESSFULLY ===")
    print("====================================================")
except Exception as e:
    # Prevents the server from crashing if database tables aren't ready yet during migrations
    print(f"User creation skipped or error: {e}", file=sys.stderr)


# 2. Your standard project URL routing
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),  # Double-check if your app folder is named 'api'
]