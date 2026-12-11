# Proofly

Proofly is a Django application for keeping product purchase details, receipts, warranty dates, and service records in one place.

## Features

- User registration, login, and logout
- User-specific product records
- Add, view, edit, and delete products
- Product search by name or brand
- Product category filtering
- Receipt upload (PDF, JPG, JPEG, PNG; maximum 5 MB)
- Warranty countdown and status
- Warranty progress indicator
- Dashboard statistics and recent products
- Expiry Radar for upcoming and expired warranties
- Service history for each product
- Cinematic public landing page with GSAP, ScrollTrigger, and Lenis

## Technology

- Python
- Django 6.1.4
- SQLite
- HTML and CSS
- Bootstrap 5
- GSAP / ScrollTrigger
- Lenis smooth scrolling

## Local setup (Windows PowerShell)

1. Open PowerShell in the project directory.
2. Create a virtual environment:

   ```powershell
   py -m venv .venv
   ```

3. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

5. Apply migrations:

   ```powershell
   python manage.py migrate
   ```

6. Create an admin account (optional):

   ```powershell
   python manage.py createsuperuser
   ```

7. Start the development server:

   ```powershell
   python manage.py runserver
   ```

8. Open `http://127.0.0.1:8000/`.

## Main routes

| Route | Purpose |
|---|---|
| `/` | Public landing page |
| `/register/` | Create an account |
| `/login/` | Login |
| `/dashboard/` | User dashboard (login required) |
| `/products/` | Product list (login required) |
| `/products/add/` | Add a product |
| `/expiry-radar/` | Upcoming and expired warranties |
| `/admin/` | Django admin |

## Configuration and security notes

- `DJANGO_SECRET_KEY` can be set as an environment variable. The fallback key in settings is for local development only.
- Set `DJANGO_DEBUG=False` and configure `DJANGO_ALLOWED_HOSTS` before deployment.
- Do not commit `.env`, `db.sqlite3`, uploaded receipts, or a real production secret key.
- User-uploaded receipts are stored under `media/receipts/` locally.
- GSAP, ScrollTrigger, Lenis, Bootstrap, and Google Fonts are loaded from CDNs, so the landing page requires an internet connection for those assets.

## Tests

Run the project tests with:

```powershell
python manage.py test
```

## Project status

This README was added during a code review because the uploaded ZIP did not contain a README file. It documents the source files inspected in this review and should be updated as the project evolves.
