# 4. Planning for failure

| Unexpected situation | How the system reacts | Recovery |
|----------------------|----------------------|----------|
| Wrong username/password | Login form shows an error; nothing is revealed about which part was wrong | User retries or uses "Forgot password?" |
| Registration with an existing username/email or weak password | Form re-displays with a clear message; no account is created | User corrects the input |
| User opens a page they may not use (e.g. buyer opens My Stores) | HTTP 403 page with a link home; vendors using cart URLs are redirected with a message | Use the correct menu |
| Not logged in on a protected page | Redirect to login | After login the cart is still in the session |
| Product sells out while in a cart | Checkout re-checks stock inside a transaction with row locks; shows "Not enough stock" and returns to the cart; no order is created | Buyer reduces quantity |
| Error half-way through checkout | The database transaction rolls back: no partial order, stock unchanged, cart kept | Buyer tries again |
| Invoice email cannot be sent | The order is already saved; a warning message tells the buyer the email failed | Order is still visible under My Orders; admin can resend |
| Reset link expired or already used | "Invalid or expired" page with a button to request a new link | Request another link |
| Vendor deletes a product/store that appears in orders | Deletion is blocked (database PROTECT) and a message explains it; no crash | Set stock to 0 instead |
| Invalid quantity or price input | Form/cart validation rejects it with a message | Correct the value |
| Page does not exist | Friendly 404 page | Navigate via menu |
| Database unavailable | Django shows an error page; no data is changed | Start MariaDB, check `.env` settings, reload |
| Bad migration or schema mismatch | `python manage.py check` and `showmigrations` reveal the problem | Fix and re-run `python manage.py migrate` |
| Data loss | Regular database backups (mysqldump) recommended in deployment | Restore from backup |

## Testing as a safety net
`python manage.py test` runs automated tests for registration, unique emails, role-based menus and access, cart/session, checkout, reviews and product ordering/search.
