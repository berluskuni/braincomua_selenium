#!/bin/bash

# --- SYSTEM CHECK BLOCK ---

# 1. Check if PostgreSQL is installed
if ! command -v psql &> /dev/null; then
    echo "Error: PostgreSQL is not installed. Run: sudo apt update && sudo apt install postgresql postgresql-contrib"
    exit 1
fi

# 2. Check if 'postgres' system user exists
if ! id "postgres" &> /dev/null; then
    echo "Error: System user 'postgres' not found. Please reinstall postgresql."
    exit 1
fi

# 3. Check if PostgreSQL service is running (critical for WSL)
if ! service postgresql status > /dev/null 2>&1; then
    echo "PostgreSQL service is not running. Attempting to start..."
    sudo service postgresql start
fi

# 4. Install system dependencies for browser automation (Selenium/Playwright)
echo "Installing system libraries for browser automation..."
sudo apt update
sudo apt install -y libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
    libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2 libgbm1 libasound2 \
    libpango-1.0-0 libcairo2

# Optimized Chrome installation for init.sh
if ! command -v google-chrome &> /dev/null; then
    echo "Installing Google Chrome Browser..."
    # Download directly to /tmp to avoid permission issues with _apt sandbox
    wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -O /tmp/google-chrome.deb
    sudo apt install -y /tmp/google-chrome.deb
    rm /tmp/google-chrome.deb
fi

# --- CORE LOGIC ---

# Check for two arguments: domain and database suffix
if [ -z "$1" ] || [ -z "$2" ]; then
    echo "Error: Missing arguments."
    echo "Usage: ./init_parser.sh <domain> <db_suffix>"
    echo "Example: ./init_parser.sh brain.com.ua selenium"
    exit 1
fi

DOMAIN=$1
DB_SUFFIX=$2

# Project naming (Based ONLY on domain)
BASE_NAME=$(echo $DOMAIN | sed 's/\.//g')
PROJECT_DIR="${BASE_NAME}_project"
ENV_DIR="${BASE_NAME}_env"

# Database naming (Domain + Suffix)
DB_NAME="${BASE_NAME}_${DB_SUFFIX}"
DB_USER="${BASE_NAME}_${DB_SUFFIX}"
DB_PASS=$(openssl rand -base64 12 | tr -d '/+=')

echo "--- Deployment started for: $DOMAIN ---"
echo "Project Directory: $PROJECT_DIR"
echo "Database Target: $DB_NAME"

# 1. Create directory structure
mkdir -p "$PROJECT_DIR" files modules results

# 2. Database & User Configuration (With password sync logic)
echo "Configuring PostgreSQL (Database: $DB_NAME, User: $DB_USER)..."

# Create database if it doesn't exist
pushd /tmp > /dev/null
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname = '$DB_NAME'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE DATABASE $DB_NAME;"

# Create user or update password if already exists (Fixes Authentication Error)
sudo -u postgres psql -c "DO \$\$ 
BEGIN 
  IF EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = '$DB_USER') THEN 
    ALTER USER $DB_USER WITH PASSWORD '$DB_PASS'; 
  ELSE 
    CREATE USER $DB_USER WITH PASSWORD '$DB_PASS'; 
  END IF; 
END \$\$;"

sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;"
sudo -u postgres psql -d "$DB_NAME" -c "GRANT ALL ON SCHEMA public TO $DB_USER;"
popd > /dev/null

# 3. Environment variables (.env)
cat <<EOF > .env
DEBUG=True
SECRET_KEY=$(openssl rand -hex 24)
DB_NAME=$DB_NAME
DB_USER=$DB_USER
DB_PASS=$DB_PASS
DB_HOST=localhost
DB_PORT=5432
DOMAIN=$DOMAIN
EOF

# 4. Requirements for Requests, BS4, Selenium, and Playwright
cat <<EOF > requirements.txt
django
django-environ
psycopg2-binary
requests
beautifulsoup4
lxml
selenium
webdriver-manager
playwright
EOF

# 5. Virtual Environment and Package Installation
echo "Setting up virtualenv and installing python packages..."
python3 -m venv "$ENV_DIR"
source "$ENV_DIR/bin/activate"
pip install --upgrade pip
pip install -r requirements.txt

# 6. Playwright Browser Installation (Required for assignments)
echo "Installing Playwright browsers (Chromium)..."
playwright install --with-deps chromium

# 7. Django Initialization
echo "Initializing Django project structure..."
if [ ! -f "$PROJECT_DIR/manage.py" ]; then
    cd "$PROJECT_DIR"
    django-admin startproject "${BASE_NAME}_project" .
    python manage.py startapp parser_app
    cd ..
else
    echo "Existing project found. Updating configuration only."
fi

# 8. settings.py Configuration (Always synced with current .env)
cat <<EOF > "${PROJECT_DIR}/${BASE_NAME}_project/settings.py"
import os
from pathlib import Path
import environ

env = environ.Env(DEBUG=(bool, False))
BASE_DIR = Path(__file__).resolve().parent.parent
environ.Env.read_env(os.path.join(BASE_DIR.parent, '.env'))

SECRET_KEY = env('SECRET_KEY')
DEBUG = env('DEBUG')
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'parser_app',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = '${BASE_NAME}_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = '${BASE_NAME}_project.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('DB_NAME'),
        'USER': env('DB_USER'),
        'PASSWORD': env('DB_PASS'),
        'HOST': env('DB_HOST'),
        'PORT': env('DB_PORT'),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
EOF

# 9. Initial Database Migrations
cd "$PROJECT_DIR"
python manage.py migrate
cd ..

# 10. Django Loader Module (modules/load_django.py)
cat <<EOF > modules/load_django.py
import os
import sys
import django

# Resolve the project root dynamically for universal execution
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '$PROJECT_DIR'))
sys.path.append(PROJECT_ROOT)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "${BASE_NAME}_project.settings")
django.setup()

print("Django ORM for $BASE_NAME (Database: $DB_NAME) initialized successfully.")
EOF

echo "--- Setup Complete ---"
echo "Project Directory: $PROJECT_DIR"
echo "Active Database: $DB_NAME"
echo "Run: source $ENV_DIR/bin/activate to start working."
