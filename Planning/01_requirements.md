# 1. System requirements

## Purpose
A web store where **vendors** run stores and sell products and **buyers** browse, add to a cart, check out, and review products.

## Users (actors)
| Actor | Description | Main goals |
|-------|-------------|-----------|
| Guest (not logged in) | Visitor | Browse and search products, read reviews, fill a cart, register, log in, reset a forgotten password |
| Buyer | Registered shopper | Everything a guest can do, plus check out, receive an emailed invoice, view own orders, leave reviews |
| Vendor | Registered seller | Create/view/edit/delete own stores; add/view/edit/delete products in those stores; **read** reviews of own products |
| Administrator | Superuser | Inspect and manage all data through Django Admin |

## Functional requirements
1. **Registration & login** with a chosen account type (Vendor or Buyer). Username and email must both be unique.
2. **Stores (vendor only):** create, view, edit, delete own stores.
3. **Products (vendor only):** add, view, edit, delete products (name, description, price, stock) in own stores.
4. **Browsing (everyone):** one product list across all stores, always ordered alphabetically by default, with search, store filter, sorting and pagination (12 per page) so 500+ products remain manageable.
5. **Cart (guest and buyer):** stored in the Django session so it survives navigation. Vendors have no cart.
6. **Checkout (buyer only):** validate stock, create an order and order lines (price snapshot), reduce stock, empty the cart, email an invoice to the buyer.
7. **Reviews:** buyers can review any product, more than once. A review is *verified* when the buyer has bought that product, otherwise *unverified*. Vendors may only read reviews (no create, edit or delete).
8. **Password reset:** email a time-limited reset link (Django token, expires after 1 hour).
9. **Profile display:** username and role are shown at the top of every page.
10. **Role-aware menu:** each user only sees links to features they are allowed to use.

## Non-functional requirements
- **Security:** hashed passwords, CSRF protection, role + permission + ownership checks on the server (hiding a link is never the only protection).
- **Data integrity:** orders are created in a database transaction; email addresses are unique; products that were ordered cannot be deleted.
- **Usability:** consistent styling from one base template, clear messages, responsive layout.
- **Maintainability:** docstrings, automated tests, migrations committed to the repository.
- **Database:** MariaDB (relational) with Django migrations.

## Main data entities
User (role) - Store - Product - Order - OrderItem - Review. Relationships: a Vendor owns many Stores; a Store has many Products; a Buyer has many Orders; an Order has many OrderItems; a Product has many Reviews (each written by a Buyer).
