# Sarojini

Sarojini is a mobile-first unisex clothing shop for Bheruji Gali, Bikaner. The project has a React + TypeScript storefront and owner dashboard backed by Django REST Framework. It uses SQLite in local development and supports PostgreSQL and S3-compatible product media in production.

## Project layout

```text
E:\TheCollection\
├── backend\       Django API, models, migrations, tests, and local media
├── frontend\      React, Vite, TypeScript, Tailwind CSS
├── README.md
└── .gitignore
```

## Run locally on Windows

Use Python 3.11 or newer, Node.js 20.19+ or 22.12+, and npm.

### 1. Backend

Open PowerShell:

```powershell
Set-Location E:\TheCollection\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

The API is at `http://127.0.0.1:8000/api/v1/`. Django admin is at `http://127.0.0.1:8000/django-admin/`. The superuser can sign in to `/admin/login` and the Django admin. Development uses SQLite, local `backend/media` uploads, and console email.

### 2. Frontend

In a second PowerShell window:

```powershell
Set-Location E:\TheCollection\frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The frontend reads `VITE_API_BASE_URL` from `.env`; its default points to the local Django API. The backend `.env.example` allows both `localhost:5173` and `127.0.0.1:5173` for CORS.

### 3. Add shop content

1. Sign in at `http://127.0.0.1:5173/admin/login` with the superuser credentials created above.
2. Add Men, Women and Unisex categories in **Admin → Categories**.
3. Add products and size/color inventory options, then upload product photos.
4. Add a shipping rule in **Admin → Shipping rules** (flat fee and optional free-shipping threshold). With no rule configured, delivery is free.
5. Set the correct `GST_RATE_PERCENT` in `backend/.env` before accepting orders. The starter default is zero because the business’s rate needs confirmation with its accountant.
6. Add banners, store contact details, offers and collections as needed.

## Run checks and tests

Backend:

```powershell
Set-Location E:\TheCollection\backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test tests
```

Frontend production build:

```powershell
Set-Location E:\TheCollection\frontend
npm run build
```

The backend tests cover guest-cart creation and merge, offer selection, server-priced checkout totals, stock release, Razorpay signature verification, and webhook idempotency.

## Admin user

Run `python manage.py createsuperuser`. Django marks this account as staff/superuser, which grants the protected owner API and dashboard access. Customer registration always creates a customer role; the client cannot grant itself admin access.

## Main features

- Storefront: category browsing, search, size/color/price filters, sorting, pagination, product galleries, sale prices, cart, guest checkout, account checkout, address book, order history/status, invoice PDF, about/contact/return/privacy pages.
- Owner panel: dashboard, categories, products/images, variant-level price and stock, collections, scheduled offers, orders/status/COD payment, invoices, customers, hero banners, store settings, shipping rules and contact messages.
- Checkout: server recomputes the best single offer, shipping, GST and total. Inventory is atomically reserved when an order is placed. Online reservations expire after `ONLINE_PAYMENT_RESERVATION_MINUTES` (30 minutes by default).
- Payment: COD and Razorpay Checkout endpoints are wired. Razorpay callback signatures are verified on the server; webhook signatures use the raw body and events are deduplicated by Razorpay event ID.

Run the expiry job every few minutes in production:

```powershell
python manage.py release_expired_orders
```

## Environment settings

Copy `backend/.env.example` to `backend/.env` for local development. Values are read by Django from that file. For production, use your hosting provider’s secret manager instead of committing secrets.

- `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`
- `DATABASE_URL` for PostgreSQL; unset uses SQLite
- `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`
- `GST_RATE_PERCENT`, `ONLINE_PAYMENT_RESERVATION_MINUTES`
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
- `MEDIA_STORAGE=local` for development or `MEDIA_STORAGE=s3` for production, plus `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME` and the deployment’s AWS credentials
- `FRONTEND_PASSWORD_RESET_URL`, `EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`

## Razorpay test setup

1. Create or sign in to your Razorpay account and switch the Dashboard to **Test Mode**.
2. Go to **Account & Settings → Website and app settings → API Keys → Generate Key**. Add the Test Key ID and Key Secret to the backend environment as `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET`. Test mode simulates payments; it does not charge customers. See [Razorpay API Keys](https://razorpay.com/docs/payments/dashboard/account-settings/api-keys/).
3. Configure a webhook for the publicly reachable HTTPS URL `https://your-domain/api/v1/payments/razorpay/webhook`, subscribe to `payment.captured`, and set a separate webhook secret as `RAZORPAY_WEBHOOK_SECRET`. The API key secret and webhook secret are different. See [Razorpay Webhooks](https://razorpay.com/docs/webhooks/).
4. Store all credentials on the backend only. Never add the Razorpay Key Secret or webhook secret to `frontend/.env` or browser code.

## Production deployment

- Use a managed PostgreSQL database; set `DATABASE_URL` and, if needed, `DB_SSLMODE`.
- Set `DJANGO_DEBUG=false`, a generated `DJANGO_SECRET_KEY`, exact `DJANGO_ALLOWED_HOSTS`, and production storefront origins for CORS/CSRF.
- Configure HTTPS at the platform/load balancer, a production email provider, and an S3 bucket or compatible object store for media. Keep uploaded media private unless you deliberately expose it through a CDN/bucket policy.
- Deploy the repository root through Vercel using the included `vercel.json`; it routes the storefront and Django API through one site origin. Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, and a persistent Postgres `DATABASE_URL` in Vercel, then run migrations. Product media needs persistent object storage.
- Run `python manage.py migrate` and `python manage.py collectstatic --noinput` during release; run the Django API behind a production WSGI server such as Gunicorn.
- Schedule `release_expired_orders` and database/media backups. Configure the matching Razorpay Live keys and Live Mode webhook only after test-mode checkout has been verified.

### Assumptions for this implementation

- Shipping free-above threshold and GST apply to the discounted merchandise subtotal; shipping itself is not included in the GST calculation.
- The store confirms its applicable GST rate before launch. Development defaults to 0% rather than guessing a tax rate.
- If no shipping rule is configured, shipping is ₹0. Set the owner’s real flat fee and free-shipping threshold in Admin → Shipping rules.
- Password reset email uses Django’s console backend locally; configure a real email provider for production.
- The live Razorpay account, live keys, public HTTPS webhook and S3/PostgreSQL resources must be provisioned by the store owner/deployment operator.
