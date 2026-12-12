# Proofly

Proofly is a Django application for keeping product purchase details, receipts, warranty dates and service records in one place.

## Features

- User registration (unique email), login and logout
- User-specific product records (users can only ever see their own data)
- Add, view, edit and delete products, with pagination
- Product search by name or brand, and category filtering
- Private receipt uploads (PDF, JPG, JPEG, PNG; maximum 5 MB) that are checked by file content, not just extension
- Receipts are only downloadable by their owner through a login-protected route
- Warranty countdown, status and progress indicator
- Dashboard statistics and recent products
- Expiry Radar for upcoming and expired warranties
- Service history for each product (add, edit and delete records)
- Cinematic public landing page with GSAP, ScrollTrigger and Lenis

## Technology

- Python 3.12+
- Django 6.1.4
- SQLite
- Bootstrap 5.3.3 and Bootstrap Icons (bundled locally in `static/vendor/`)
- GSAP / ScrollTrigger and Lenis (bundled locally in `static/vendor/`)
- WhiteNoise for serving static files

Only the Google Fonts stylesheet is loaded from the internet; the pages fall back to system fonts if it is unavailable.

## Local setup (Windows PowerShell)

1. Open PowerShell in the project directory.
2. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. Enable development mode. Debug is **off by default** for safety, so set this once per terminal session:

   ```powershell
   $env:DJANGO_DEBUG = "True"
   ```

5. Apply migrations and (optionally) create an admin account:

   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. Start the development server and open `http://127.0.0.1:8000/`:

   ```powershell
   python manage.py runserver
   ```

On macOS/Linux use `python3 -m venv .venv`, `source .venv/bin/activate` and `export DJANGO_DEBUG=True`.

## Main routes

| Route | Purpose |
|---|---|
| `/` | Public landing page |
| `/register/` | Create an account |
| `/login/` | Login |
| `/dashboard/` | User dashboard (login required) |
| `/products/` | Product list with search, filter and pages (login required) |
| `/products/add/` | Add a product |
| `/products/<id>/receipt/` | Download a receipt (owner only) |
| `/expiry-radar/` | Upcoming and expired warranties |
| `/admin/` | Django admin |

## Configuration (environment variables)

| Variable | Purpose | Default |
|---|---|---|
| `DJANGO_DEBUG` | Enable debug mode (development only) | `False` |
| `DJANGO_SECRET_KEY` | Secret key. **Required** when debug is off | none |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names | `127.0.0.1,localhost` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated origins, e.g. `https://proofly.example.com` | empty |
| `DJANGO_HTTPS` | HTTPS redirect, HSTS and secure cookies | on when debug is off |
| `DJANGO_BEHIND_PROXY` | Trust `X-Forwarded-Proto` from a TLS-terminating proxy | `False` |

Generate a secret key with:

```
python -c "import secrets; print(secrets.token_urlsafe(60))"
```

## Deployment checklist

1. Set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` and (if behind a proxy) `DJANGO_BEHIND_PROXY=True`.
2. Run `python manage.py collectstatic --noinput` and `python manage.py migrate`.
3. Serve with a production server such as gunicorn (`gunicorn config.wsgi`).
4. Run `python manage.py check --deploy`; it should report no issues.
5. Keep `media/` on persistent storage and back it up, because receipts live there. SQLite and the local media folder suit a single small server; use PostgreSQL and object storage for anything larger.

## Security notes

- Receipts are never exposed through a public URL. They are stored under random names in `media/receipts/<user id>/` and only delivered by an authenticated, owner-checked view.
- Uploads are validated for size, extension and real file signature (PDF, JPEG, PNG).
- Replaced or deleted receipts are removed from disk.
- Do not commit `.env`, `db.sqlite3`, uploaded receipts or a real secret key (all are in `.gitignore`).

## Tests

```
python manage.py test
```

The suite covers model logic and status boundaries, ownership isolation across every route, receipt validation and cleanup, product and service record validation, search and pagination, and the dashboard counters.

## Project layout

```
config/        Django project settings and root URLs
warranties/    App: models, forms, validators, views, tests, migrations
templates/     base.html plus page templates
static/        css/, js/ and vendor/ (bundled front-end libraries)
```
