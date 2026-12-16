# eCommerce API documentation

Base URL (development): `http://127.0.0.1:8000/api/`

**Authentication:** HTTP Basic (username + password of an existing account) on every request.
**Formats:** JSON by default; add `?format=xml` (or `Accept: application/xml`) for XML. Lists are paginated (`?page=2`).

Examples use `curl`; replace `vendor1` / `YourPassword` with real credentials (`-u user:password`).

## Stores

### List stores - buyers and vendors
```bash
curl -u buyer1:YourPassword http://127.0.0.1:8000/api/stores/
curl -u buyer1:YourPassword "http://127.0.0.1:8000/api/stores/?format=xml"
```

### Create a store - vendors only
```bash
curl -u vendor1:YourPassword -X POST http://127.0.0.1:8000/api/stores/ \
  -H "Content-Type: application/json" \
  -d '{"name": "BaconShop", "description": "We sell bacon!"}'
```
Optional `"vendor": <your user id>` may be included; a different ID gives **403**. Response **201**:
```json
{"id": 3, "vendor": 1, "vendor_name": "vendor1", "name": "BaconShop", "description": "We sell bacon!"}
```

### List vendors - buyers and vendors
Returns the vendors that own a store, so you can find the IDs used below.
```bash
curl -u buyer1:YourPassword http://127.0.0.1:8000/api/vendors/
```
```json
{"results": [{"id": 1, "username": "vendor1", "store_count": 2}]}
```

### Stores of one vendor - buyers and vendors
```bash
curl -u buyer1:YourPassword http://127.0.0.1:8000/api/vendors/1/stores/
```

## Products

### Products in a store - buyers and vendors
```bash
curl -u buyer1:YourPassword http://127.0.0.1:8000/api/stores/3/products/
```

### Add a product to your own store - vendors only
```bash
curl -u vendor1:YourPassword -X POST http://127.0.0.1:8000/api/stores/3/products/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Bacon 500g", "description": "Smoked", "price": "89.99", "stock": 20}'
```

## Reviews

### Read reviews of your products - vendors only
Newest first; each review names its product and store. Only products that have reviews appear, and reviews of other vendors' products are never returned.
```bash
curl -u vendor1:YourPassword http://127.0.0.1:8000/api/reviews/
curl -u vendor1:YourPassword "http://127.0.0.1:8000/api/reviews/?product=5"
```

## Status codes
| Code | Meaning |
|------|---------|
| 200 / 201 | Success / created |
| 400 | Invalid data (details in the body) |
| 401 | Missing or wrong credentials |
| 403 | Authenticated but not allowed (buyer on vendor endpoint, someone else's store) |
| 404 | Store/vendor not found |
| 405 | Method not allowed (no update/delete/review writing in the API) |

A ready-made Postman collection is in `postman/eCommerce_API.postman_collection.json` (import it into Postman and set the collection variables).
