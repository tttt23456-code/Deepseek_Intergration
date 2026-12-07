#!/usr/bin/env python
"""
Setup script for Django authentication system.
This script will:
1. Run migrations to create the UserProfile table
2. Create a superuser for admin access
3. Create some example users
"""

import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment BEFORE importing any Django models
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'django_dr1_project.settings')
django.setup()

# Now import Django models after setup
from django.contrib.auth.models import User
from django.core.management import execute_from_command_line

def setup_database():
    """Run database migrations"""
    print("Running database migrations...")
    execute_from_command_line(['manage.py', 'makemigrations'])
    execute_from_command_line(['manage.py', 'migrate'])
    print("Database migrations completed!")

def create_superuser():
    """Create a superuser for admin access"""
    print("Creating superuser...")
    try:
        # Check if superuser already exists
        if User.objects.filter(is_superuser=True).exists():
            print("Superuser already exists!")
            return
        
        # Create superuser
        username = 'admin'
        email = 'admin@carbonmind.com'
        password = 'admin54448LOGin#@'
        
        user = User.objects.create_superuser(username, email, password)
        user.userprofile.user_group = 'normal_user'
        user.userprofile.save()
        
        print(f"Superuser created successfully!")
        print(f"Username: {username}")
        print(f"Password: {password}")
        print(f"Email: {email}")
        
    except Exception as e:
        print(f"Error creating superuser: {e}")

def create_example_users():
    """Create some example users for testing"""
    print("Creating example users...")
    
    example_users = [
        {
            'username': 'testuser1',
            'email': 'user1@example.com',
            'password': 'test123',
            'user_group': 'normal_user'
        },
        {
            'username': 'testuser2',
            'email': 'user2@example.com',
            'password': 'test123',
            'user_group': 'normal_user'
        }
    ]
    
    for user_data in example_users:
        try:
            if not User.objects.filter(username=user_data['username']).exists():
                user = User.objects.create_user(
                    username=user_data['username'],
                    email=user_data['email'],
                    password=user_data['password']
                )
                user.userprofile.user_group = user_data['user_group']
                user.userprofile.save()
                print(f"Created user: {user_data['username']}")
            else:
                print(f"User {user_data['username']} already exists!")
        except Exception as e:
            print(f"Error creating user {user_data['username']}: {e}")

def main():
    """Main setup function"""
    print("Setting up Django authentication system...")
    print("=" * 50)
    
    # Run migrations
    #setup_database()
    #print()
    
    # Create superuser
    create_superuser()
    print()
    
    # Create example users
    create_example_users()
    print()
    
    print("Setup completed!")
    print("=" * 50)
    print("You can now:")
    print("1. Start the Django server: python manage.py runserver")
    print("2. Access the admin interface at: http://localhost:8000/admin")
    print("3. Use the API endpoints for authentication")
    print()
    print("API Endpoints:")
    print("- POST /register - Register a new user")
    print("- POST /login - Login user")
    print("- POST /logout - Logout user")
    print("- GET /auth-status - Check authentication status")
    print("- POST /chat_func - Chat function (available to guests and users)")
    print("- POST /rag_file_upload - Upload files (authenticated users only)")

if __name__ == '__main__':
    main() 