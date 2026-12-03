#!/usr/bin/env bash
# ==============================================================================
# Mithila Sutra — PythonAnywhere One-Command Setup Script
# ==============================================================================
set -o errexit

echo "=== Setting up Mithila Sutra on PythonAnywhere ==="

# 1. Create virtualenv if it doesn't exist
if [ ! -d ".venv" ]; then
  echo "Creating Python virtual environment (.venv)..."
  python3 -m venv .venv
fi

source .venv/bin/activate

# 2. Install dependencies
echo "Installing Python packages..."
pip install --upgrade pip
pip install -r requirements.txt

# 3. Create .env if missing
if [ ! -f ".env" ]; then
  echo "Generating .env configuration..."
  SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(50))")
  cat > .env <<EOF
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=${SECRET_KEY}
DJANGO_ALLOWED_HOSTS=.pythonanywhere.com,localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=https://*.pythonanywhere.com
DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_EMAIL=concierge@mithilasutra.com
DJANGO_SUPERUSER_PASSWORD=MithilaSutra2026!
WHATSAPP_NUMBER=9779707419064
EOF
  echo "✓ Created .env (please update DJANGO_SUPERUSER_PASSWORD after first login)."
fi

# 4. Run database migrations
echo "Running database migrations..."
python manage.py migrate --no-input

# 5. Collect static files
echo "Collecting static files..."
python manage.py collectstatic --no-input

# 6. Seed initial brand settings & 5-stamp milestones
echo "Seeding initial Mithila Sutra data..."
python manage.py seed_production

echo "=== Setup Complete! Now configure your WSGI & Static/Media mappings in the Web tab and click Reload. ==="
