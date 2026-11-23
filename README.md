# WearWell — Luxury E-Commerce Catalog & Concierge Showcase

WearWell is a production-ready, modern e-commerce product showcase website built with **Django 6.1**, responsive **Tailwind CSS**, and dynamic **WhatsApp direct concierge inquiries**.

> **Note**: In accordance with the brand's bespoke showcase business model, this platform intentionally **excludes** a shopping cart, checkout, or automated payment gateways. Instead, all customer purchase inquiries route directly to an admin-configurable WhatsApp concierge with rich, pre-filled product details.

---

## 🌟 Key Highlights & Features

### 1. Public Storefront (Customer-Facing)
- **Fluid Responsive Layout**: Mobile-first architecture, optimized for phones, tablets, and high-DPI desktop viewports.
- **Home Showcase**:
  - Animated luxury hero section with brand badge, serif typography, and call-to-actions.
  - Featured collections grid with interactive hover zoom and item counts.
  - Curated highlights product grid with stock status and discount badges.
  - The Atelier narrative & sustainability craftsmanship statement.
  - Direct WhatsApp concierge banner.
- **Curated Catalog (`/products/`)**:
  - Full-text search across titles, descriptions, categories, and SKUs.
  - Category dropdown filter, stock availability filter, and price/alphabetical sorting.
  - Clean pagination with query parameter retention.
- **Product Detail (`/products/<slug>/`)**:
  - Multi-image interactive gallery with thumbnail switcher.
  - Prominent **"Inquire on WhatsApp"** button generating pre-filled inquiries:
    ```
    Hello WearWell,
    I would like to inquire about purchasing:
    • Product: Napoli Double-Breasted Wool Blazer [SKU: WW-TAIL-01]
    • Category: Men's Tailoring
    • Price: $680.00
    • Availability: In Stock
    View details: https://...
    ```
  - Specifications accordion (materials, weave, fit, care instructions).
  - One-click "Copy Link" with instant visual feedback and WhatsApp sharing.
  - Related pairings from the same collection.
- **Category Browsing (`/categories/` & `/categories/<slug>/`)**:
  - High-res cover imagery, item counts, and direct links to filtered catalog views.
- **About & Philosophy (`/about/`)**:
  - The slow-fashion manifesto, atelier heritage, and explanations of why direct concierge inquiries benefit luxury shoppers.
- **Contact Concierge (`/contact/`)**:
  - Direct studio contact information, phone, email, hours.
  - Interactive contact form that persists inquiries to the database and offers immediate redirection to WhatsApp.
- **Live Search Modal**:
  - Activated via keyboard shortcut `Ctrl+K` / `Cmd+K` or search icon with live suggestions API.
- **Floating WhatsApp Badge**:
  - Floating action button with pulsing animation in the bottom-right corner for general store inquiries.

---

### 2. Staff Management Dashboard (`/dashboard/`)
- Protected by `@staff_required` decorator (accessible only to authenticated staff/superuser accounts).
- **Dashboard Overview**:
  - Metrics: Total products, active public items, in-stock count, active categories, total and unread customer inquiries.
  - WhatsApp status widget showing current routing number with an instant live test link.
  - Recent products table and recent customer messages.
- **Product Management (Full CRUD)**:
  - Add / edit / delete products.
  - Multiple image upload with Pillow image optimization, thumbnail auto-resizing, and primary image toggle.
  - Pricing, original MSRP (for auto discount calculations), and stock availability flags.
  - JSON-based technical specifications.
- **Category Management (Full CRUD)**:
  - Add / edit / delete wardrobe categories with images, ordering indices, and featured flags.
- **Customer Inquiries Desk**:
  - Manage incoming inquiries, toggle read/unread status, and safely delete records.
- **Site & WhatsApp Configuration**:
  - Update WhatsApp routing phone number (with country-code validation), default greeting, business address, currency symbol, hero copy, and social links.
- **Confirmation Modals**:
  - Universal confirmation dialog preventing accidental deletions.

---

## 🏗️ Project Architecture

```
wearwell/
├── .env                         # Local environment variables
├── .env.example                 # Example environment template
├── manage.py                    # Django management script
├── requirements.txt             # Project dependencies
├── db.sqlite3                   # SQLite database
│
├── wearwell/                    # Project Configuration
│   ├── __init__.py
│   ├── settings.py              # Environment-based configuration, Media/Static URLs
│   ├── urls.py                  # Root URL configuration & media serving
│   ├── wsgi.py
│   └── asgi.py
│
├── catalog/                     # Core WearWell Application
│   ├── models.py                # SiteSettings, Category, Product, ProductImage, ContactInquiry
│   ├── views.py                 # Storefront CBVs + Custom Staff Dashboard Views
│   ├── urls.py                  # Public routes & /dashboard/ endpoints
│   ├── forms.py                 # CategoryForm, ProductForm (Multiple files), SiteSettingsForm, ContactInquiryForm
│   ├── admin.py                 # Django standard admin integration with image previews
│   ├── context_processors.py    # Universal injection of site_settings & nav_categories
│   ├── tests.py                 # Complete test suite
│   └── management/
│       └── commands/
│           └── seed_wearwell.py # Management command to populate luxury sample data
│
├── templates/
│   ├── base.html                # Master layout with Tailwind & Google Fonts
│   ├── components/
│   │   ├── navbar.html          # Responsive sticky header & mobile drawer
│   │   ├── footer.html          # Brand footer with concierge info
│   │   ├── product_card.html    # Reusable product card with WhatsApp inquiry button
│   │   ├── whatsapp_float.html  # Floating WhatsApp widget
│   │   ├── search_modal.html    # Live search overlay (Ctrl+K)
│   │   └── messages.html        # Floating toast alerts
│   ├── store/
│   │   ├── home.html            # Luxury hero, featured collections, curated highlights
│   │   ├── product_list.html    # Filterable catalog with search and sorting
│   │   ├── product_detail.html  # Multi-image gallery & WhatsApp inquiry box
│   │   ├── category_list.html   # Collections grid
│   │   ├── category_detail.html # Collection product view
│   │   ├── about.html           # Brand narrative & craftsmanship
│   │   └── contact.html         # Interactive form & studio details
│   └── dashboard/
│       ├── base_dashboard.html  # Admin sidebar & topbar layout
│       ├── overview.html        # Metrics, store stats, recent records
│       ├── product_list.html    # Product inventory table with filters
│       ├── product_form.html    # Product CRUD with multi-image gallery manager
│       ├── category_list.html   # Categories table
│       ├── category_form.html   # Category CRUD
│       ├── settings_form.html   # WhatsApp & site settings editor
│       ├── inquiries_list.html  # Customer messages desk
│       ├── confirm_delete.html  # Safe deletion confirmation
│       └── login.html           # Luxury staff login screen
│
├── static/
│   ├── css/
│   │   └── styles.css           # Custom animations, aspect ratios, scrollbars
│   ├── js/
│   │   └── main.js              # Gallery switcher, search modal, toast dismiss, copy links
│   └── images/
│       ├── logo.svg             # Vector brand mark
│       ├── favicon.svg          # Favicon icon
│       └── placeholder-product.svg
│
└── media/                       # User uploads (categories, products, site logo)
```

---

## 🚀 Quick Setup & Installation

### 1. Prerequisites
- Python 3.10+ (tested on Python 3.12, 3.13, 3.15)
- pip

### 2. Virtual Environment Setup
```powershell
# Create virtual environment
python -m venv .venv

# Activate on Windows PowerShell
.venv\Scripts\Activate.ps1

# Activate on macOS / Linux
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Ensure `.env` contains:
```ini
DJANGO_SECRET_KEY=your-secure-random-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,*
```

### 5. Apply Migrations
```bash
python manage.py migrate
```

### 6. Populate Sample Seed Data
Run the custom seeder command to generate sample categories, luxury products, placeholder images, and the default staff account:
```bash
python manage.py seed_wearwell
```

> **Default Staff Credentials**:
> - **Username**: `admin`
> - **Password**: `admin123`

### 7. Run the Development Server
```bash
python manage.py runserver
```

Now open:
- **Public Storefront**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Staff Dashboard**: [http://127.0.0.1:8000/dashboard/](http://127.0.0.1:8000/dashboard/)
- **Standard Django Admin**: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

---

## 🧪 Running Automated Tests
```bash
python manage.py test catalog
```

---

## 🌐 Production Deployment Best Practices
1. Set `DJANGO_DEBUG=False` in `.env`.
2. Generate a fresh, cryptographically strong `DJANGO_SECRET_KEY`.
3. Set `DJANGO_ALLOWED_HOSTS` to your registered production domains.
4. Run `python manage.py collectstatic` to bundle static assets into `staticfiles/`.
5. Serve media and static files using WhiteNoise, Nginx, or an AWS S3 bucket.
6. Run behind a production WSGI/ASGI server such as Gunicorn or Uvicorn behind Nginx reverse proxy with SSL/TLS.

