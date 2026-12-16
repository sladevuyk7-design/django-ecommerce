# 5. Web API plan (Part 2)

## 5.1 Purpose
Let third-party applications (and Postman) work with the store data over HTTP:
- **Vendors** create stores, add products to their own stores and read reviews of their products.
- **Buyers and vendors** retrieve the stores of each vendor and the products of each store.

## 5.2 Representation of the existing models
| Model | Serialised fields | Writable through the API? |
|-------|------------------|---------------------------|
| Store | `id`, `vendor` (owner ID), `vendor_name`, `name`, `description` | Create (vendor). The owner is always the authenticated vendor, never taken from the body. |
| Product | `id`, `store`, `store_name`, `name`, `description`, `price`, `stock` | Create (owner of the store). The store comes from the URL. |
| Review | `id`, `product`, `product_name`, `buyer`, `rating`, `comment`, `verified_purchase`, `created_at` | Read only (vendors, own products) |
| Order, OrderItem, User | not exposed | no (privacy / not required) |

**Formats:** JSON is the default. XML is available with `?format=xml` or `Accept: application/xml` (using `djangorestframework-xml`). Requests may also be sent as XML. Lists are paginated (20 per page) with `count`, `next`, `previous`, `results`.

## 5.3 Endpoints
Resources are nouns, plural, lowercase, nested to show ownership; HTTP methods carry the action; standard status codes are used (REST best practice).

| Method | URL | Who | Purpose | Success |
|--------|-----|-----|---------|---------|
| GET | `/api/stores/` | buyer, vendor | List all stores (`?vendor=<id>` filter) | 200 |
| POST | `/api/stores/` | vendor | Create a store | 201 |
| GET | `/api/vendors/` | buyer, vendor | List vendors that own stores | 200 |
| GET | `/api/vendors/<vendor_id>/stores/` | buyer, vendor | Stores of one vendor | 200 |
| GET | `/api/stores/<store_id>/products/` | buyer, vendor | Products in a store | 200 |
| POST | `/api/stores/<store_id>/products/` | vendor who owns the store | Add a product | 201 |
| GET | `/api/reviews/` | vendor (own products only; `?product=<id>`) | Read reviews | 200 |

Other methods return **405 Method Not Allowed** - the API deliberately offers no update/delete or review writing.

## 5.4 Error handling
| Situation | Response |
|-----------|----------|
| No / wrong credentials | 401 Unauthorized (`WWW-Authenticate: Basic`) |
| Buyer calls a vendor-only endpoint | 403 Forbidden |
| Vendor adds product to another vendor's store | 403 Forbidden |
| Body `vendor` ID differs from the authenticated vendor | 403 Forbidden |
| Invalid/missing fields (e.g. no name, price 0) | 400 Bad Request with field errors |
| Unknown store, or vendor ID that is not a vendor | 404 Not Found |
| Unsupported method | 405 Method Not Allowed |

## 5.5 Authentication and access control
1. **HTTP Basic Authentication** on every request (REST is stateless: credentials travel with each call; no session cookie). Use HTTPS in production.
2. **Authenticated by default** (`IsAuthenticated`) so no data is public.
3. **Role check** `IsVendor` on all vendor-only endpoints.
4. **Django model permission** (`ecommerce.add_store`, `ecommerce.add_product`) from the Vendors group.
5. **Ownership check** - products can only be added to the vendor's own stores; reviews are filtered to the vendor's own products.
6. The server sets owner/store itself; clients cannot choose them.

## 5.6 Sequence diagram
See `api_sequence_diagram.svg` in this folder (open it in a browser). The Mermaid version below renders on GitHub.

```mermaid
sequenceDiagram
    actor C as Client (Postman / app)
    participant A as Django REST API
    participant P as Authentication & Permissions
    participant D as Database

    C->>A: POST /api/stores/ (Basic auth + JSON/XML)
    A->>P: Check credentials, vendor role, add_store permission
    P->>D: Look up user, role, permissions
    D-->>P: User record
    alt not authenticated
        P-->>A: fail
        A-->>C: 401 Unauthorized
    else authenticated but not a vendor
        P-->>A: fail
        A-->>C: 403 Forbidden
    else vendor
        A->>A: Validate data with serializer
        alt invalid
            A-->>C: 400 Bad Request + errors
        else valid
            A->>D: INSERT store (owner = vendor)
            D-->>A: Saved
            A-->>C: 201 Created + store
        end
    end

    C->>A: POST /api/stores/{id}/products/
    A->>P: Authenticate, vendor, add_product
    A->>D: Load store, compare owner
    alt not the owner
        A-->>C: 403 Forbidden
    else owner
        A->>D: INSERT product
        A-->>C: 201 Created + product
    end

    C->>A: GET /api/vendors/{id}/stores/ or /api/stores/{id}/products/
    A->>P: Authenticate (any role)
    A->>D: SELECT (paginated)
    A-->>C: 200 OK + list (JSON or XML)

    C->>A: GET /api/reviews/
    A->>P: Authenticate + vendor role
    alt buyer
        A-->>C: 403 Forbidden
    else vendor
        A->>D: SELECT reviews of own products
        A-->>C: 200 OK + reviews
    end
```

## 5.7 External API (Practical task 2)
`/external-posts/` calls JSONPlaceholder `GET /posts` through `ecommerce/functions/jsonplaceholder.py`. The helper accepts an optional user ID (`userId` query parameter), checks the status code, parses JSON, extracts `id`, `title`, `body`, `userId`, and returns `[]` on any request/JSON error so the page shows a fallback message instead of crashing.
