# Research notes: requests, HTTP, JSON, XML and REST APIs

Use these notes to guide your own research and write-up. Rephrase them in your own words and add the sources you consulted.

## Python requests module and HTTP requests

`requests` is a third-party Python library for making HTTP requests to web servers and APIs. It provides methods such as `get()`, `post()`, `put()`, `patch()` and `delete()`. A client sends a request containing a method, URL, headers and sometimes a body. The server responds with a status code, headers and often a response body. Common status codes include 200 (success), 201 (created), 400 (bad request), 401 (unauthorised), 403 (forbidden), 404 (not found) and 500 (server error).

Example:

```python
import requests

response = requests.get("https://api.example.com/items", timeout=10)
response.raise_for_status()
items = response.json()
```

Advantages of `requests`:
1. Simple, readable API for common HTTP operations.
2. Handles headers, query parameters, cookies and authentication conveniently.
3. Supports JSON request and response handling.
4. Supports timeouts, sessions and connection reuse.

Disadvantages / limitations:
1. It is an additional dependency rather than part of Python's standard library.
2. Synchronous calls can block while waiting for a server.
3. Network failures, timeouts and HTTP errors still need to be handled by the developer.
4. It does not automatically make an API secure; developers must use HTTPS, protect credentials and validate data.

## JSON

JSON (JavaScript Object Notation) is a text format for exchanging structured data. It represents objects as key/value pairs and arrays as ordered lists. It supports strings, numbers, booleans, null, arrays and objects.

Advantages:
1. Human-readable and relatively compact.
2. Widely supported by programming languages and web APIs.
3. Maps naturally to common data structures such as dictionaries and lists.
4. Usually less verbose than XML for similar data.

Disadvantages:
1. The basic format does not include a formal comment syntax.
2. Standard JSON has no native date, binary, decimal or object-reference type; conventions are needed.
3. Schemas and validation rules are separate from the JSON syntax itself.
4. Large or deeply nested JSON documents can be difficult to inspect and validate manually.

## XML

XML (Extensible Markup Language) is a text markup format that represents structured data using nested tags and attributes. It is used in document formats, configuration, and some data-exchange systems.

Advantages:
1. Supports a structured, hierarchical representation.
2. Allows a document to be validated against schemas such as XSD.
3. Supports namespaces to distinguish vocabularies.
4. Supports mixed content and metadata through elements and attributes.

Disadvantages:
1. Often more verbose than JSON.
2. Can be harder for people to read and write by hand.
3. Parsing and namespace handling can be more complicated.
4. Unsafe parser configurations can expose applications to XML external entity (XXE) attacks; secure parser settings are essential.

## RESTful APIs

REST (Representational State Transfer) is an architectural style for networked applications. A REST-style API exposes resources identified by URLs and uses standard HTTP methods. For example, `GET /products/` retrieves products, `POST /products/` creates a product, `GET /products/12/` retrieves one product, `PUT` or `PATCH` updates it, and `DELETE` removes it. REST commonly uses stateless requests: each request carries the information needed to process it. JSON is a common representation, though REST is not limited to JSON.

Advantages:
1. Uses familiar HTTP methods and status codes.
2. Stateless request handling can make services easier to scale.
3. Resource URLs provide a consistent way to organise data.
4. APIs can be consumed by different clients, such as websites, mobile apps and other services.

Disadvantages:
1. Stateless requests may repeat authentication and context information.
2. Poorly designed endpoints can require multiple requests or return too much data.
3. Versioning and backward compatibility require planning.
4. Security, authorisation, rate limiting, validation and documentation must be designed and maintained.

## Suggested references to consult

- Python Requests documentation: https://requests.readthedocs.io/
- MDN HTTP overview: https://developer.mozilla.org/en-US/docs/Web/HTTP
- JSON specification overview: https://www.json.org/
- W3C XML: https://www.w3.org/XML/
- MDN REST overview: https://developer.mozilla.org/en-US/docs/Glossary/REST
- Django documentation: https://docs.djangoproject.com/

Record the date you accessed each source and follow your institution's referencing style.
