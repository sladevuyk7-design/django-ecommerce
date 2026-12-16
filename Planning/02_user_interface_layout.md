# 2. User interface plan

All pages extend one template (`ecommerce/templates/ecommerce/base.html`) styled by `ecommerce/static/ecommerce/style.css`, so layout and colours are consistent.

## Page frame (every page)
```
+--------------------------------------------------------------+
| Signed in as <username>  [VENDOR | BUYER | ADMIN]  email      |  <- profile bar
+--------------------------------------------------------------+
| Django eCommerce            menu links ...                   |  <- navigation
+--------------------------------------------------------------+
| (success / error / info messages)                            |
| page content                                                 |
+--------------------------------------------------------------+
```
The profile bar shows "Browsing as guest" when nobody is logged in, so users always know which account they are using.

## Menus per role
| Role | Menu |
|------|------|
| Guest | Products - Cart (n) - Log in - Register |
| Buyer | Products - Cart (n) - My Orders - Log out |
| Vendor | Products - My Stores - Log out (no cart, no orders) |

## Pages
| Page | Who | Layout notes |
|------|-----|--------------|
| Products (home) | Everyone | Filter bar (search, store, sort) above a responsive card grid; each card shows name, store, price, stock, reviews. Buyers/guests get quantity + "Add to cart"; logged-in buyers get "Leave a review"; vendors see neither. Pagination at the bottom. |
| Register / Log in / Password reset | Guests | Centred card with the form and helper links |
| Cart | Guest, Buyer | Table of items, remove buttons, total, "Proceed to checkout" |
| Checkout / Order confirmation | Buyer | Summary table, confirm button, then order confirmation |
| My Orders | Buyer | One card per order with date, items and total |
| My Stores (vendor dashboard) | Vendor | Cards per store with Edit/Delete/Add product buttons and a product table including read-only reviews |
| Create/Edit forms, delete confirmation | Vendor / Buyer (reviews) | Centred card, Save and Cancel buttons |
| 403 / 404 | Anyone | Friendly message with a link back to Products |

## UX principles
- Primary action is a blue button; destructive actions are red and always ask for confirmation.
- Messages confirm each action (store created, product added, order placed).
- Disabled "Add to cart" when stock is 0; quantity limited to available stock.
