# Mithila Sutra — PythonAnywhere Deployment Guide

This guide walks you through hosting **Mithila Sutra** on **[PythonAnywhere](https://www.pythonanywhere.com/)** (Free Beginner Account).

> **Why PythonAnywhere works great here:**
> - **Persistent SQLite database & uploaded media**: Unlike ephemeral free tiers, your `db.sqlite3` and uploaded saree/candle photos in `media/` stay saved on disk.
> - **Zero-sleep**: Your site stays online without cold-start delays.

---

## Step 1: Open a Bash Console on PythonAnywhere

1. Log in to **[pythonanywhere.com](https://www.pythonanywhere.com/)**.
2. Go to the **Consoles** tab and click **Bash** under *Start a new console*.
3. Clone your GitHub repository:
   ```bash
   git clone https://github.com/aasis2002/mithila-sutra.git
   cd mithila-sutra
   ```
4. Run the automated setup script:
   ```bash
   bash pythonanywhere_setup.sh
   ```
   This script automatically:
   - Creates `.venv` and installs `requirements.txt`
   - Generates a secure `.env` file with a random `DJANGO_SECRET_KEY`
   - Runs `python manage.py migrate`
   - Runs `python manage.py collectstatic --no-input`
   - Seeds your **Mithila Sutra** settings, categories, **5-Stamp Privilege Milestones**, and `admin` superuser (`MithilaSutra2026!`).

---

## Step 2: Create the Web App in PythonAnywhere

1. Open the **Web** tab (top navigation) and click **Add a new web app**.
2. Click **Next** on your domain (`<your-username>.pythonanywhere.com`).
3. Choose **Manual configuration** (do **not** choose "Django", because we are using your existing repo + `.venv`).
4. Choose **Python 3.12** (or **3.11** / **3.10**) matching the version in your Bash console, then click **Next**.

---

## Step 3: Configure Virtualenv, Static Files & Media

Still in the **Web** tab:

### 1. Virtualenv
Scroll to **Virtualenv** and enter the path (replace `<your-username>` with your actual PythonAnywhere username):
```text
/home/<your-username>/mithila-sutra/.venv
```

### 2. Static Files & Media Mappings
Scroll to **Static files** and add these two entries:

| URL | Directory |
| :--- | :--- |
| `/static/` | `/home/<your-username>/mithila-sutra/staticfiles` |
| `/media/` | `/home/<your-username>/mithila-sutra/media` |

---

## Step 4: Configure the WSGI Configuration File

1. In the **Web** tab under **Code**, click the **WSGI configuration file** link (e.g. `/var/www/<your-username>_pythonanywhere_com_wsgi.py`).
2. **Delete everything** inside that file and paste the following (replace `<your-username>` with your actual PythonAnywhere username):

```python
import os
import sys
from dotenv import load_dotenv

project_home = '/home/<your-username>/mithila-sutra'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

load_dotenv(os.path.join(project_home, '.env'))

os.environ['DJANGO_SETTINGS_MODULE'] = 'wearwell.settings'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

3. Click **Save** (top right).

---

## Step 5: Reload & Launch!

1. Go back to the **Web** tab and click the green **Reload `<your-username>.pythonanywhere.com`** button.
2. Visit your live site:
   - **Storefront**: `https://<your-username>.pythonanywhere.com/`
   - **Business Dashboard & Loyalty CRM**: `https://<your-username>.pythonanywhere.com/dashboard/login/`
   - **Django Admin**: `https://<your-username>.pythonanywhere.com/admin/`
   - **Health Check**: `https://<your-username>.pythonanywhere.com/health/`

> [!IMPORTANT]
> **Default Admin Login** (auto-created by `seed_production`):
> - **Username**: `admin`
> - **Password**: `MithilaSutra2026!`
>
> Change this password right away in the Bash console:
> ```bash
> cd ~/mithila-sutra && source .venv/bin/activate && python manage.py changepassword admin
> ```

---

## Updating Your Site Later

Whenever you push new code to GitHub, open a PythonAnywhere Bash console and run:
```bash
cd ~/mithila-sutra
git pull origin main
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --no-input
```
Then click **Reload** in the **Web** tab.
