#!/bin/bash
# backend/setup_database.sh
# Database setup and migration script for Tutoring Platform

echo "=========================================="
echo "Tutoring Platform - Database Setup"
echo "=========================================="

# Step 1: Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "❌ Virtual environment not activated!"
    echo "Please activate your virtual environment first:"
    echo "  source venv/bin/activate  (Linux/Mac)"
    echo "  venv\\Scripts\\activate    (Windows)"
    exit 1
fi

echo "✅ Virtual environment detected: $VIRTUAL_ENV"

# Step 2: Check if PostgreSQL is running
echo ""
echo "Checking PostgreSQL connection..."
python -c "
import os
import sys
import psycopg2
from dotenv import load_dotenv

load_dotenv()

try:
    conn = psycopg2.connect(
        dbname=os.getenv('DB_NAME', 'tutoring_platform'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD'),
        host=os.getenv('DB_HOST', 'localhost'),
        port=os.getenv('DB_PORT', '5432')
    )
    conn.close()
    print('✅ PostgreSQL connection successful!')
except Exception as e:
    print(f'❌ PostgreSQL connection failed: {e}')
    sys.exit(1)
"

if [ $? -ne 0 ]; then
    exit 1
fi

# Step 3: Make migrations
echo ""
echo "Creating migrations..."
python manage.py makemigrations users
python manage.py makemigrations enrollments
python manage.py makemigrations sessions
python manage.py makemigrations payments

if [ $? -ne 0 ]; then
    echo "❌ Failed to create migrations"
    exit 1
fi

echo "✅ Migrations created successfully"

# Step 4: Show migration plan
echo ""
echo "Migration plan:"
python manage.py showmigrations

# Step 5: Run migrations
echo ""
echo "Running migrations..."
python manage.py migrate

if [ $? -ne 0 ]; then
    echo "❌ Migration failed"
    exit 1
fi

echo "✅ Migrations applied successfully"

# Step 6: Create superuser (if not exists)
echo ""
echo "Creating superuser..."
python manage.py shell << EOF
from django.contrib.auth import get_user_model
User = get_user_model()

if not User.objects.filter(email='admin@tutoring.com').exists():
    User.objects.create_superuser(
        email='admin@tutoring.com',
        password='admin123',
        role='admin',
        first_name='Admin',
        last_name='User'
    )
    print('✅ Superuser created: admin@tutoring.com / admin123')
else:
    print('ℹ️  Superuser already exists')
EOF

# Step 7: Load initial data (optional)
echo ""
read -p "Do you want to load sample data? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Loading sample data..."
    python manage.py loaddata fixtures/sample_data.json
    echo "✅ Sample data loaded"
fi

# Step 8: Collect static files
echo ""
echo "Collecting static files..."
python manage.py collectstatic --noinput

echo ""
echo "=========================================="
echo "✅ Database setup completed successfully!"
echo "=========================================="
echo ""
echo "You can now:"
echo "  1. Start development server: python manage.py runserver"
echo "  2. Access admin panel: http://localhost:8000/admin/"
echo "  3. Login with: admin@tutoring.com / admin123"
echo ""