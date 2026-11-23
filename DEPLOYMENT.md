# Mithila Sutra — Cloud Deployment Guide

This guide walks you through deploying **Mithila Sutra** to the internet on **Render.com** (100% Free Tier) with a free PostgreSQL database, automated GitHub continuous deployment, free HTTPS/SSL, and custom domain support.

---

## Why Render.com is the Best Free Choice for Django

| Feature | Render.com (Recommended) | PythonAnywhere | Vercel |
| :--- | :--- | :--- | :--- |
| **Free Plan** | ✅ Web Service + PostgreSQL | ✅ Basic Web app | ⚠️ Complex Serverless |
| **Custom Domain** | ✅ Free SSL on custom domain | ❌ Paid accounts only | ✅ Free SSL |
| **Database** | ✅ Free Managed PostgreSQL | ⚠️ MySQL only | ❌ External DB needed |
| **WSGI Server** | ✅ Gunicorn with multi-workers | ⚠️ Manual WSGI reloads | ⚠️ Lambda cold starts |
| **Continuous Deploy** | ✅ Automatic git push deploy | ❌ Manual bash pulls | ✅ Automatic |
| **Best Server Region** | ✅ Singapore (Lowest latency for Nepal) | ⚠️ US/EU only | ✅ Edge |

---

## Step 1: Push Project to GitHub

1. Open your terminal in `C:\Users\aasis\Desktop\Business\wearwell`.
2. Create a new repository on [GitHub](https://github.com/new) named `mithila-sutra` (choose **Public** or **Private**).
3. Push your repository:

```bash
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/mithila-sutra.git
git branch -M main
git push -u origin main
```

---

## Step 2: Deploy to Render in 3 Minutes

### Option A: 1-Click Blueprint (Easiest)
1. Go to [Render Dashboard](https://dashboard.render.com/) and sign up/log in (using your GitHub account).
2. Click **New +** &rarr; **Blueprint**.
3. Select your `mithila-sutra` repository.
4. Render will read [`render.yaml`](./render.yaml) automatically:
   - Sets up the free **Web Service** in Singapore.
   - Sets up the free **PostgreSQL Database**.
   - Generates secure random `SECRET_KEY` and admin credentials.
5. Click **Apply**.
6. Render will run `./build.sh`, run migrations, compress static files with WhiteNoise, seed the 10 milestone rewards, and launch your live site!

---

### Option B: Manual Web Service Setup
If you prefer configuring manually without Blueprint:

1. **Create Free PostgreSQL Database**:
   - Go to Render &rarr; **New +** &rarr; **PostgreSQL**.
   - Name: `mithila-sutra-db`
   - Region: `Singapore`
   - Plan: `Free`
   - Copy the **Internal Database URL** once created.

2. **Create Web Service**:
   - Click **New +** &rarr; **Web Service**.
   - Connect your `mithila-sutra` GitHub repository.
   - **Name**: `mithila-sutra`
   - **Region**: `Singapore`
   - **Branch**: `main`
   - **Runtime**: `Python 3`
   - **Build Command**: `./build.sh`
   - **Start Command**: `gunicorn wearwell.wsgi:application --workers 2 --threads 4`
   - **Plan**: `Free`

3. **Add Environment Variables**:
   Under the **Environment** tab of your Web Service, add:

   | Key | Value |
   | :--- | :--- |
   | `PYTHON_VERSION` | `3.12.8` |
   | `DJANGO_DEBUG` | `False` |
   | `DJANGO_SECRET_KEY` | *(Click Generate or paste a long random string)* |
   | `DJANGO_ALLOWED_HOSTS` | `.onrender.com,localhost,127.0.0.1` |
   | `DATABASE_URL` | *(Paste Internal Database URL from step 1)* |
   | `DJANGO_SUPERUSER_USERNAME` | `admin` |
   | `DJANGO_SUPERUSER_PASSWORD` | `YourSecurePasswordHere!` |
   | `DJANGO_SUPERUSER_EMAIL` | `concierge@mithilasutra.com` |

4. Click **Create Web Service**.

---

## Step 3: Access Your Live Atelier Storefront

Once the deploy displays **"Live"**:
- **Storefront URL**: `https://mithila-sutra.onrender.com`
- **Staff Dashboard**: `https://mithila-sutra.onrender.com/dashboard/login/`
- **Django Admin**: `https://mithila-sutra.onrender.com/admin/`

---

## Step 4 (Optional): Add Custom Domain (e.g. `mithilasutra.com`)

1. In Render, open your web service &rarr; **Settings** &rarr; **Custom Domains**.
2. Click **Add Custom Domain** and enter `mithilasutra.com` and `www.mithilasutra.com`.
3. Add the CNAME or ALIAS records provided by Render into your domain registrar (Namecheap, Cloudflare, or GoDaddy).
4. Render automatically provisions a free SSL certificate within minutes!
