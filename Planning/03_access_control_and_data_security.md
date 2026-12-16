# 3. Access control and data security plan

## Authentication
- Django's built-in authentication with a custom `User` model (`role` = BUYER or VENDOR).
- Passwords are hashed by Django and checked by the standard password validators (length, common passwords, numeric-only, similarity).
- Sessions identify the logged-in user and hold the shopping cart. Logging out clears the session.

## Authorisation (three layers)
1. **Role check** - decorators `vendor_required`, `buyer_required` and `not_vendor` (`ecommerce/permissions.py`).
2. **Django model permissions** - groups are created automatically after `migrate`:
   - *Vendors*: add/change/delete/view Store and Product, view Review (read only).
   - *Buyers*: view Store/Product, add/view Review, add/view Order and OrderItem.
   Views call `require_perm(...)` so a missing permission returns HTTP 403.
3. **Ownership check** - a vendor may only edit/delete their own stores and products; other IDs return HTTP 403.

## Access matrix
| Action | Guest | Buyer | Vendor |
|--------|:----:|:----:|:----:|
| Browse / search products, read reviews | yes | yes | yes |
| Use cart | yes | yes | no |
| Checkout, My Orders | no (login) | yes | no |
| Create review | no | yes | **no** |
| Edit / delete review | no | no | **no** |
| Create/edit/delete stores and products | no | no | own only |
| Vendor dashboard (My Stores) | no | no | yes |

Menus are also hidden per role, but the server enforces every rule independently of the menu.

## Protecting data
- **CSRF** tokens on every POST form; all state-changing actions require POST.
- **Unique emails** (form + database constraint, case-insensitive) so invoices and password resets reach the right person.
- **Password reset** uses Django's signed, single-use token that expires after one hour; the reset page never reveals whether an email exists.
- **Secrets** (secret key, database password, email credentials) are read from environment variables / a git-ignored `.env`; `.env.example` documents the names.
- **SQL injection** is avoided by using the Django ORM only; **XSS** is avoided by Django's automatic template escaping.
- **Least privilege** database user (`ecommerce_user`) with rights only on the project database.
- **Verified reviews** are computed on the server from real order data; the user cannot set the flag.
