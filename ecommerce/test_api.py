"""Tests for the REST API (Part 2) and the JSONPlaceholder integration."""

import base64
from decimal import Decimal
from unittest import mock

import requests
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from .functions.jsonplaceholder import get_posts
from .models import Product, Review, Store
from .tests import PASSWORD, make_product, make_user

User = get_user_model()


def basic(username):
    """Build an HTTP Basic Authorization header value for a test user."""
    token = base64.b64encode(f"{username}:{PASSWORD}".encode()).decode()
    return f"Basic {token}"


class ApiBase(APITestCase):
    """Create one vendor, a second vendor and a buyer for API tests."""

    def setUp(self):
        """Create users, a store and a product owned by the first vendor."""
        self.vendor = make_user("vendor", User.Role.VENDOR)
        self.other_vendor = make_user("vendor2", User.Role.VENDOR)
        self.buyer = make_user("buyer", User.Role.BUYER)
        self.product = make_product(self.vendor, "Book", "10.00", 5)
        self.store = self.product.store

    def get(self, url, username=None, **extra):
        """GET ``url`` optionally authenticating as ``username``."""
        if username:
            extra["HTTP_AUTHORIZATION"] = basic(username)
        return self.client.get(url, **extra)

    def post(self, url, data, username=None):
        """POST JSON ``data`` optionally authenticating as ``username``."""
        extra = {"HTTP_AUTHORIZATION": basic(username)} if username else {}
        return self.client.post(url, data, format="json", **extra)


class AuthenticationTests(ApiBase):
    """Unauthenticated users must be refused everywhere."""

    def test_anonymous_cannot_read(self):
        """GET without credentials returns 401."""
        self.assertEqual(self.get(reverse("api_store_list")).status_code, 401)

    def test_anonymous_cannot_create(self):
        """POST without credentials returns 401 and creates nothing."""
        response = self.post(reverse("api_store_list"), {"name": "X"})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(Store.objects.count(), 1)

    def test_wrong_password_rejected(self):
        """Bad credentials return 401."""
        response = self.client.get(
            reverse("api_store_list"),
            HTTP_AUTHORIZATION="Basic " + base64.b64encode(b"vendor:wrong").decode(),
        )
        self.assertEqual(response.status_code, 401)


class StoreApiTests(ApiBase):
    """Vendors create stores; buyers and vendors read them."""

    def test_vendor_can_create_store(self):
        """A vendor creates a store owned by themselves."""
        response = self.post(reverse("api_store_list"), {"name": "New", "description": "d"}, "vendor")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["vendor"], self.vendor.id)
        self.assertTrue(Store.objects.filter(name="New", owner=self.vendor).exists())

    def test_vendor_id_in_body_must_match(self):
        """Creating a store for another vendor's ID is forbidden."""
        response = self.post(reverse("api_store_list"),
                             {"vendor": self.other_vendor.id, "name": "Sneaky"}, "vendor")
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Store.objects.filter(name="Sneaky").exists())

    def test_matching_vendor_id_accepted(self):
        """The lesson-style body containing the vendor's own ID works."""
        response = self.post(reverse("api_store_list"),
                             {"vendor": self.vendor.id, "name": "Mine"}, "vendor")
        self.assertEqual(response.status_code, 201)

    def test_buyer_cannot_create_store(self):
        """Buyers receive 403 when trying to create a store."""
        response = self.post(reverse("api_store_list"), {"name": "Nope"}, "buyer")
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Store.objects.filter(name="Nope").exists())

    def test_invalid_data_returns_400(self):
        """A missing store name returns 400 with the error details."""
        response = self.post(reverse("api_store_list"), {"description": "no name"}, "vendor")
        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.data)

    def test_buyer_and_vendor_can_list_stores(self):
        """Both roles can retrieve stores."""
        for username in ("buyer", "vendor"):
            response = self.get(reverse("api_store_list"), username)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["count"], 1)

    def test_stores_of_a_vendor(self):
        """The per-vendor endpoint returns only that vendor's stores."""
        Store.objects.create(owner=self.other_vendor, name="Other")
        response = self.get(reverse("api_vendor_stores", args=[self.vendor.id]), "buyer")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([s["name"] for s in response.data["results"]], [self.store.name])

    def test_unknown_or_buyer_vendor_id_is_404(self):
        """A buyer's ID is not a vendor, so the endpoint returns 404."""
        response = self.get(reverse("api_vendor_stores", args=[self.buyer.id]), "vendor")
        self.assertEqual(response.status_code, 404)

    def test_put_and_delete_not_allowed(self):
        """The collection endpoint does not allow modifying or deleting."""
        url = reverse("api_store_list")
        self.assertEqual(self.client.put(url, {}, format="json", HTTP_AUTHORIZATION=basic("vendor")).status_code, 405)
        self.assertEqual(self.client.delete(url, HTTP_AUTHORIZATION=basic("vendor")).status_code, 405)


class VendorListApiTests(ApiBase):
    """Buyers and vendors can discover vendor IDs."""

    def test_buyer_lists_vendors_with_stores(self):
        """Only vendors owning a store are listed."""
        response = self.get(reverse("api_vendors"), "buyer")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([v["username"] for v in response.data["results"]], ["vendor"])

    def test_anonymous_unauthorised(self):
        """Anonymous users receive 401."""
        self.assertEqual(self.get(reverse("api_vendors")).status_code, 401)


class ProductApiTests(ApiBase):
    """Vendors add products to their own stores; everyone signed in can list them."""

    def url(self):
        """URL of the products endpoint for the vendor's store."""
        return reverse("api_store_products", args=[self.store.id])

    def test_vendor_adds_product_to_own_store(self):
        """A vendor can add a product to their own store."""
        response = self.post(self.url(), {"name": "Pen", "description": "", "price": "2.50", "stock": 4}, "vendor")
        self.assertEqual(response.status_code, 201)
        product = Product.objects.get(name="Pen")
        self.assertEqual(product.store, self.store)
        self.assertEqual(product.price, Decimal("2.50"))

    def test_vendor_cannot_add_to_other_vendors_store(self):
        """Adding to someone else's store is forbidden."""
        response = self.post(self.url(), {"name": "Hack", "price": "1.00", "stock": 1}, "vendor2")
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Product.objects.filter(name="Hack").exists())

    def test_buyer_cannot_add_product(self):
        """Buyers cannot add products."""
        response = self.post(self.url(), {"name": "Hack", "price": "1.00", "stock": 1}, "buyer")
        self.assertEqual(response.status_code, 403)

    def test_invalid_price_rejected(self):
        """A zero price fails validation."""
        response = self.post(self.url(), {"name": "Free", "price": "0", "stock": 1}, "vendor")
        self.assertEqual(response.status_code, 400)

    def test_list_products_in_store(self):
        """Buyers and vendors can retrieve the products of a store."""
        for username in ("buyer", "vendor2"):
            response = self.get(self.url(), username)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["results"][0]["name"], "Book")

    def test_unknown_store_is_404(self):
        """An unknown store ID returns 404."""
        self.assertEqual(self.get(reverse("api_store_products", args=[9999]), "buyer").status_code, 404)


class ReviewApiTests(ApiBase):
    """Vendors read reviews of their own products; buyers cannot use this endpoint."""

    def setUp(self):
        """Add a review on this vendor's product and one on another vendor's product."""
        super().setUp()
        self.other_product = make_product(self.other_vendor, "Other", "5.00", 1)
        Review.objects.create(product=self.product, buyer=self.buyer, rating=5, comment="Great")
        Review.objects.create(product=self.other_product, buyer=self.buyer, rating=1, comment="Bad")

    def test_vendor_sees_only_own_reviews(self):
        """The reviews list is limited to the vendor's own products."""
        response = self.get(reverse("api_reviews"), "vendor")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([r["comment"] for r in response.data["results"]], ["Great"])

    def test_review_includes_product_and_store(self):
        """Each review identifies its product and store."""
        row = self.get(reverse("api_reviews"), "vendor").data["results"][0]
        self.assertEqual(row["product_name"], "Book")
        self.assertEqual(row["store_name"], self.store.name)

    def test_buyer_forbidden(self):
        """Buyers receive 403."""
        self.assertEqual(self.get(reverse("api_reviews"), "buyer").status_code, 403)

    def test_anonymous_unauthorised(self):
        """Anonymous users receive 401."""
        self.assertEqual(self.get(reverse("api_reviews")).status_code, 401)

    def test_reviews_cannot_be_created_through_api(self):
        """POST is not allowed on the reviews endpoint."""
        response = self.post(reverse("api_reviews"), {"product": self.product.id, "rating": 5, "comment": "x"}, "vendor")
        self.assertEqual(response.status_code, 405)


class FormatTests(ApiBase):
    """The API supports both JSON and XML representations."""

    def test_json_default(self):
        """JSON is returned by default."""
        response = self.get(reverse("api_store_list"), "buyer")
        self.assertIn("application/json", response["Content-Type"])

    def test_xml_via_format_parameter(self):
        """?format=xml returns XML."""
        response = self.get(reverse("api_store_list") + "?format=xml", "buyer")
        self.assertEqual(response.status_code, 200)
        self.assertIn("xml", response["Content-Type"])
        self.assertIn(b"<name>", response.content)


class JsonPlaceholderHelperTests(SimpleTestCase):
    """The helper must parse data, send the filter and never crash (network is mocked)."""

    SAMPLE = [{"userId": 1, "id": 1, "title": "t", "body": "b", "extra": "ignored"}]

    def fake_response(self, data=None):
        """Build a mock successful response."""
        response = mock.Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = self.SAMPLE if data is None else data
        return response

    def test_parses_posts(self):
        """Only id, title, body and user_id are kept."""
        with mock.patch("ecommerce.functions.jsonplaceholder.requests.get", return_value=self.fake_response()) as get:
            posts = get_posts()
        self.assertEqual(posts, [{"id": 1, "title": "t", "body": "b", "user_id": 1}])
        self.assertEqual(get.call_args.kwargs["params"], {})
        self.assertEqual(get.call_args.kwargs["timeout"], 10)

    def test_user_id_sent_as_query_parameter(self):
        """A user ID becomes the userId query parameter."""
        with mock.patch("ecommerce.functions.jsonplaceholder.requests.get", return_value=self.fake_response()) as get:
            get_posts(user_id=1)
        self.assertEqual(get.call_args.kwargs["params"], {"userId": 1})

    def test_network_error_returns_empty_list(self):
        """Connection errors are swallowed."""
        with mock.patch("ecommerce.functions.jsonplaceholder.requests.get", side_effect=requests.ConnectionError):
            self.assertEqual(get_posts(), [])

    def test_http_error_returns_empty_list(self):
        """A 404/500 response yields an empty list."""
        response = self.fake_response()
        response.raise_for_status.side_effect = requests.HTTPError("500")
        with mock.patch("ecommerce.functions.jsonplaceholder.requests.get", return_value=response):
            self.assertEqual(get_posts(), [])

    def test_bad_json_returns_empty_list(self):
        """Invalid or unexpected JSON yields an empty list."""
        response = self.fake_response()
        response.json.side_effect = ValueError("bad json")
        with mock.patch("ecommerce.functions.jsonplaceholder.requests.get", return_value=response):
            self.assertEqual(get_posts(), [])
        with mock.patch("ecommerce.functions.jsonplaceholder.requests.get", return_value=self.fake_response([{"id": 1}])):
            self.assertEqual(get_posts(), [])


class ExternalPostsViewTests(TestCase):
    """The /external-posts/ page shows posts or the fallback message."""

    def test_posts_displayed(self):
        """Titles, bodies and sample user IDs appear on the page."""
        posts = [{"id": 1, "title": "Hello title", "body": "Hello body", "user_id": 3}]
        with mock.patch("ecommerce.views.get_posts", return_value=posts):
            html = self.client.get(reverse("external_posts")).content.decode()
        self.assertIn("Hello title", html)
        self.assertIn("Hello body", html)
        self.assertIn("Sample user ID: 3", html)

    def test_user_filter_passed_to_helper(self):
        """?user_id=1 is passed to get_posts."""
        with mock.patch("ecommerce.views.get_posts", return_value=[]) as helper:
            self.client.get(reverse("external_posts"), {"user_id": "1"})
        helper.assert_called_once_with(user_id=1)

    def test_fallback_message(self):
        """An empty result shows the fallback message."""
        with mock.patch("ecommerce.views.get_posts", return_value=[]):
            html = self.client.get(reverse("external_posts")).content.decode()
        self.assertIn("Posts could not be loaded at this time.", html)

    def test_url_path(self):
        """The page lives at /external-posts/."""
        self.assertEqual(reverse("external_posts"), "/external-posts/")
