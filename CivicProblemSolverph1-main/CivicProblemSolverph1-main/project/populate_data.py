# Script to populate sample data for the civic tracker
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'civic_tracker.settings')
django.setup()

from django.contrib.auth.models import User
from issues.models import IssueCategory, Issue, UserProfile

# Create superuser
try:
    admin_user = User.objects.create_superuser(
        username='admin',
        email='admin@example.com',
        password='admin123'
    )
    print("Created superuser: admin/admin123")
except:
    print("Superuser already exists")

# Create sample categories
categories_data = [
    {'name': 'Potholes', 'description': 'Road surface damage and potholes', 'priority_multiplier': 1.2},
    {'name': 'Drainage', 'description': 'Water drainage and flooding issues', 'priority_multiplier': 1.5},
    {'name': 'Waste Management', 'description': 'Garbage collection and disposal issues', 'priority_multiplier': 1.0},
    {'name': 'Stray Animals', 'description': 'Stray dog and animal control', 'priority_multiplier': 0.8},
    {'name': 'Street Lighting', 'description': 'Broken or missing street lights', 'priority_multiplier': 1.1},
    {'name': 'Traffic Signals', 'description': 'Malfunctioning traffic lights and signals', 'priority_multiplier': 1.8},
]

for cat_data in categories_data:
    category, created = IssueCategory.objects.get_or_create(
        name=cat_data['name'],
        defaults={
            'description': cat_data['description'],
            'priority_multiplier': cat_data['priority_multiplier']
        }
    )
    if created:
        print(f'Created category: {category.name}')

# Create sample users and issues
sample_users = [
    {'username': 'citizen1', 'email': 'citizen1@example.com', 'password': 'pass123'},
    {'username': 'citizen2', 'email': 'citizen2@example.com', 'password': 'pass123'},
]

for user_data in sample_users:
    user, created = User.objects.get_or_create(
        username=user_data['username'],
        defaults={
            'email': user_data['email'],
            'first_name': user_data['username'].title()
        }
    )
    if created:
        user.set_password(user_data['password'])
        user.save()
        UserProfile.objects.get_or_create(user=user, defaults={'credit_score': 100})
        print(f'Created user: {user.username}')

# Create sample issues
if User.objects.filter(username='citizen1').exists():
    citizen1 = User.objects.get(username='citizen1')
    pothole_cat = IssueCategory.objects.get(name='Potholes')
    
    issue, created = Issue.objects.get_or_create(
        title='Large pothole on Main Street',
        defaults={
            'description': 'There is a very large pothole on Main Street near the intersection with Oak Avenue. It is causing damage to vehicles and is dangerous for cyclists.',
            'category': pothole_cat,
            'severity': 'high',
            'reporter': citizen1,
            'address': 'Main Street & Oak Avenue',
            'latitude': 40.7128,
            'longitude': -74.0060,
        }
    )
    if created:
        issue.calculate_priority_score()
        print(f'Created issue: {issue.title}')

print("Sample data created successfully!")
