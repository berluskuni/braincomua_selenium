import os
import sys
import django

# Resolve the project root dynamically for universal execution
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'braincomua_project'))
sys.path.append(PROJECT_ROOT)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "braincomua_project.settings")
django.setup()

print("Django ORM for braincomua (Database: braincomua_selenium) initialized successfully.")
