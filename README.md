# Django eCommerce Application

A Django web store where **vendors** manage stores and products and **buyers** browse, add products to a session cart, check out (invoice by email) and leave reviews.

## Features

- Registration and login as a **Vendor** or **Buyer** (custom user model with a `role`); usernames and **email addresses are unique**.
- The signed-in user's name and role are shown at the top of every page.
- Role-aware menus and server-side permissions:
  - Vendor menu: My Stores, Products, Reviews, Vendors, Stores. Vendors can create/view/edit/delete their own stores and products and **read** reviews on the Reviews page (newest first, showing the product and store; only their own products that have reviews). They cannot shop, check out, view orders, or create/edit/delete reviews.
  - Buyer menu: Products, Vendors, Stores, Cart, My Orders. Buyers can browse Vendors -> their Stores -> the Products in each store, add to the cart, check out and leave reviews. They cannot open vendor management pages.
- Product list across all stores, ordered A-Z by default, with search, store filter, sorting and pagination.
- Session-backed cart; checkout creates an order, reduces stock, clears the cart and emails an invoice.
- Reviews are **verified** when the buyer purchased the product, otherwise **unverified**. A buyer may review a product more than once.
- Password reset by emailed, time-limited link (1 hour).
- MariaDB database with migrations, basic CSS styling, docstrings and automated tests.
- **Part 2:** a secure REST API under `/api/` (JSON or XML) and an integration with the external JSONPlaceholder API at `/external-posts/`.
- Planning documents (including the API plan and sequence diagram) are in the `Planning/` folder.

---

## 1. Get the project from GitHub

Clone the live repository for this project:

```powershell
git clone https://github.com/sladevuyk7-design/django-ecommerce.git
cd django-ecommerce
```

You are now inside the project folder (it contains `manage.py`). Do all remaining steps here.

## 2. Create the virtual environment and install dependencies

Requires Python 3.11+.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` once in that terminal and activate again.

## 3. Create the MariaDB database

1. Install MariaDB Server and remember the administrator password.
2. Open HeidiSQL or the MariaDB client as an administrator and run `database_setup.sql` (change the password in it if you wish).
3. Copy `.env.example` to `.env` and put your real values in it:

```powershell
copy .env.example .env
```

`.env` is ignored by git, so your password is never uploaded. (You may instead set the same names as environment variables.)

## 4. Create the tables and run the site

```powershell
python manage.py check
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

`migrate` applies Django's own migrations plus `ecommerce/migrations/0001_initial.py` and `0002_unique_email_ordering_reviews.py`, and automatically creates the **Vendors** and **Buyers** groups with their permissions.

> The project uses a custom user model (`AUTH_USER_MODEL = "ecommerce.User"`). Always start from a **fresh database**; do not switch an existing database that used Django's default user model. If an older database already contains users sharing an email address, remove the duplicates before running `migrate` (emails must now be unique).

Open `http://127.0.0.1:8000/` for the shop and `http://127.0.0.1:8000/admin/` for Django Admin.

## 5. Try the main workflow

1. Register a **Vendor** (`/register/`), create a store and add products.
2. Log out, register a **Buyer** with a different email address.
3. Browse, search and sort products, add some to the cart and check out. The invoice appears in the terminal running `runserver` (console email backend).
4. Leave a review as the buyer (verified if the product was purchased). Leave a second one to confirm multiple reviews work.
5. Log in as the vendor and open **My Stores** to read the reviews (read-only). Note there is no cart or My Orders for vendors.
6. Test password reset at `/accounts/password_reset/`; the link is printed in the terminal.

## 6. Run the automated tests

```powershell
python manage.py test
```

`python manage.py test` also runs the API tests (authentication, vendor/buyer permissions, XML/JSON, validation) and the JSONPlaceholder tests (network calls are mocked, so no internet is needed for tests).

The database user needs permission to create a test database (`database_setup.sql` grants `ALL PRIVILEGES` on `django_ecommerce`; for tests also run `GRANT ALL ON test_django_ecommerce.* TO 'ecommerce_user'@'localhost';`).

## 7. Email

Development uses `django.core.mail.backends.console.EmailBackend` (emails print in the terminal). For real email, switch to the SMTP backend in `ecommerce_project/settings.py` and read the credentials from `.env`; never commit them.

## 8. Part 2 - REST API

The API uses Django REST framework with HTTP Basic authentication. Every endpoint needs a username and password; write endpoints are limited to vendors.

| Method | URL | Who | Purpose |
|--------|-----|-----|---------|
| GET | `/api/stores/` | buyer, vendor | List stores (`?vendor=<id>`) |
| POST | `/api/stores/` | vendor | Create a store |
| GET | `/api/vendors/<vendor_id>/stores/` | buyer, vendor | Stores of one vendor |
| GET | `/api/stores/<store_id>/products/` | buyer, vendor | Products in a store |
| POST | `/api/stores/<store_id>/products/` | owner vendor | Add a product |
| GET | `/api/reviews/` | vendor | Read reviews of own products |

Add `?format=xml` for XML instead of the default JSON. Full examples are in `API_DOCUMENTATION.md`. Import `postman/eCommerce_API.postman_collection.json` into Postman, set the collection variables (usernames, passwords, ids) and run the requests; each request name states the expected status code.

Example (replace the credentials):

```powershell
curl.exe -u vendor1:YourPassword -X POST http://127.0.0.1:8000/api/stores/ -H "Content-Type: application/json" -d "{\"name\": \"BaconShop\", \"description\": \"We sell bacon\"}"
```

Planning for the API (models, endpoints, security, errors and a sequence diagram) is in `Planning/05_api_plan.md` and `Planning/api_sequence_diagram.svg`.

## 9. Part 2 - External API (JSONPlaceholder)

Visit `http://127.0.0.1:8000/external-posts/` (needs internet). The page shows sample posts fetched by `ecommerce/functions/jsonplaceholder.py` using the `requests` module. Use the filter on the page or `?user_id=1` to show only one sample user's posts. If the external API cannot be reached, a fallback message is shown instead of an error.

## 10. Project layout

```
manage.py
Planning/                 requirements, UI plan, access control, failure plan, API plan, sequence diagram
postman/                  Postman collection for the API
API_DOCUMENTATION.md      endpoint documentation and curl examples
ecommerce_project/        settings and root URLs
ecommerce/                models, views, forms, permissions, cart, templates, static CSS, tests
ecommerce/serializers.py  DRF serializers
ecommerce/api_views.py    API views (api_urls.py, api_permissions.py)
ecommerce/functions/      jsonplaceholder.py - external API helper
RESEARCH_NOTES.md         research task notes
database_setup.sql        MariaDB database/user creation
.env.example              names of the settings kept in .env
```
