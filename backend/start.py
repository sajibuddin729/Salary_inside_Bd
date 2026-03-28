#!/usr/bin/env python
"""
Startup script for Django development server.
Handles initialization and starts the development server.
"""
import os
import sys
import django
from pathlib import Path

# Add project directory to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

def create_env_file():
    """Create .env file if it doesn't exist."""
    env_file = BASE_DIR / '.env'
    if not env_file.exists():
        print("[v0] Creating .env file...")
        env_content = """SECRET_KEY=dev-insecure-key-for-development-only
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0,*.vercel.app
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=db.sqlite3
CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000,http://0.0.0.0:8000
CACHE_TYPE=locmem
"""
        env_file.write_text(env_content)
        print("[v0] Created .env file")

def create_directories():
    """Create necessary directories."""
    dirs = ['logs', 'staticfiles', 'media', 'apps/users/migrations', 
            'apps/companies/migrations', 'apps/salaries/migrations', 'apps/seo/migrations']
    for d in dirs:
        (BASE_DIR / d).mkdir(exist_ok=True, parents=True)

def initialize_django():
    """Initialize Django and database."""
    print("[v0] Initializing Django...")
    
    try:
        # Setup Django
        django.setup()
        print("[v0] Django setup complete")
    except Exception as e:
        print(f"[v0] Django setup error: {e}")
        import traceback
        traceback.print_exc()
    
    # Run migrations
    print("[v0] Running database migrations...")
    from django.core.management import call_command
    try:
        call_command('migrate', '--run-syncdb', verbosity=0)
        print("[v0] Database setup completed")
    except Exception as e:
        print(f"[v0] Migration info: {e}")
    
    # Create superuser if needed
    print("[v0] Checking superuser...")
    from django.contrib.auth import get_user_model
    User = get_user_model()
    try:
        if not User.objects.filter(email='admin@example.com').exists():
            User.objects.create_superuser(
                email='admin@example.com',
                password='admin123456',
                username='admin'
            )
            print("[v0] Created superuser: admin@example.com / admin123456")
        else:
            print("[v0] Superuser already exists")
    except Exception as e:
        print(f"[v0] Superuser creation info: {e}")
    
    # Collect static files
    print("[v0] Collecting static files...")
    try:
        call_command('collectstatic', '--noinput', '--clear', verbosity=0)
        print("[v0] Static files collected")
    except Exception as e:
        print(f"[v0] Static collection info: {e}")

def main():
    """Main startup function."""
    print("[v0] Starting Salary Insight BD application...")
    
    # Get port from environment or default to 8000
    port = os.environ.get('PORT', '8000')
    host = '0.0.0.0'
    
    create_env_file()
    create_directories()
    initialize_django()
    
    # Start development server
    print(f"\n[v0] Starting Django development server on http://{host}:{port}")
    print("[v0] Admin panel available at /admin/")
    print("[v0] Default credentials: admin@example.com / admin123456")
    print("[v0] Press Ctrl+C to stop the server\n")
    
    from django.core.management import call_command
    try:
        call_command('runserver', f'{host}:{port}', verbosity=1)
    except KeyboardInterrupt:
        print("\n[v0] Server stopped")
        sys.exit(0)
    except Exception as e:
        print(f"\n[v0] Server error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
