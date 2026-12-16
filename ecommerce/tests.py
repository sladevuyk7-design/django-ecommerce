"""Automated tests for registration, roles, permissions, cart, reviews and listing."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .cart import Cart
from .models import Order, OrderItem, Product, Review, Store

User = get_user_model()
PASSWORD = "StrongPass!234"


def make_user(username, role):
    """Create a user with a unique email, the given role and the matching group."""
    user = User.objects.create_user(
        username, email=f"{username}@example.com", password=PASSWORD, role=role
    )
    group_name = "Vendors" if role == User.Role.VENDOR else "Buyers"
    user.groups.add(Group.objects.get(name=group_name))
    return user


def make_product(owner, name="Book", price="10.00", stock=5):
    """Create a store for ``owner`` and one product inside it."""
    store = Store.objects.create(owner=owner, name=f"{owner.username} store")
    return Product.objects.create(store=store, name=name, price=price, stock=stock)


class RegistrationTests(TestCase):
    """Verify account roles are persisted and linked to their Django groups."""

    def register(self, username, email, role):
        """Post the registration form and return the response."""
        return self.client.post(reverse("register"), {
            "username": username, "email": email, "role": role,
            "password1": PASSWORD, "password2": PASSWORD,
        })

    def test_buyer_registration_assigns_group(self):
        """A new buyer should be saved with the buyer role and group."""
        self.assertEqual(self.register("buyer1", "buyer@example.com", "BUYER").status_code, 302)
        user = User.objects.get(username="buyer1")
        self.assertEqual(user.role, User.Role.BUYER)
        self.assertTrue(user.groups.filter(name="Buyers").exists())

    def test_vendor_registration_assigns_group(self):
        """A new vendor should be saved with the vendor role and group."""
        self.assertEqual(self.register("vendor1", "vendor@example.com", "VENDOR").status_code, 302)
        user = User.objects.get(username="vendor1")
        self.assertEqual(user.role, User.Role.VENDOR)
        self.assertTrue(user.groups.filter(name="Vendors").exists())

    def test_duplicate_email_is_rejected(self):
        """A second account with the same email (any letter case) must not be created."""
        self.register("first", "same@example.com", "BUYER")
        self.client.logout()
        response = self.register("second", "SAME@example.com", "VENDOR")
        self.assertEqual(response.status_code, 200)  # form re-displayed with an error
        self.assertFalse(User.objects.filter(username="second").exists())


class MenuAndRoleTests(TestCase):
    """Vendors and buyers must only see and reach their own functionality."""

    def setUp(self):
        """Create one vendor and one buyer."""
        self.vendor = make_user("vendor", User.Role.VENDOR)
        self.buyer = make_user("buyer", User.Role.BUYER)

    def test_vendor_menu_has_no_cart_or_orders(self):
        """The vendor navigation shows My Stores but no cart or My Orders."""
        self.client.login(username="vendor", password=PASSWORD)
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn("My Stores", html)
        self.assertNotIn("My Orders", html)
        self.assertNotIn("Cart (", html)
        self.assertIn("Vendor", html)

    def test_buyer_menu_has_no_my_stores(self):
        """The buyer navigation shows the cart and orders but not My Stores."""
        self.client.login(username="buyer", password=PASSWORD)
        html = self.client.get(reverse("home")).content.decode()
        self.assertNotIn("My Stores", html)
        self.assertIn("My Orders", html)
        self.assertIn("Cart (", html)
        self.assertIn("Buyer", html)

    def test_buyer_cannot_open_vendor_pages(self):
        """Buyers receive 403 on the store dashboard and store creation."""
        self.client.login(username="buyer", password=PASSWORD)
        self.assertEqual(self.client.get(reverse("store_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("store_create")).status_code, 403)

    def test_vendor_cannot_use_cart_orders_or_checkout(self):
        """Vendors are redirected away from the cart and blocked from orders/checkout."""
        self.client.login(username="vendor", password=PASSWORD)
        self.assertEqual(self.client.get(reverse("cart_detail")).status_code, 302)
        self.assertEqual(self.client.get(reverse("order_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("checkout")).status_code, 403)


class CartTests(TestCase):
    """Verify shopping cart entries are persisted in the session."""

    def test_cart_is_stored_in_session(self):
        """Adding a product should preserve its ID and quantity in session."""
        product = make_product(make_user("vendor", User.Role.VENDOR))
        self.client.post(reverse("cart_add", args=[product.pk]), {"quantity": 2})
        self.assertEqual(self.client.session["cart"][str(product.pk)], 2)

    def test_cart_calculates_subtotal(self):
        """The cart iterator should return the expected line total."""
        product = make_product(make_user("vendor2", User.Role.VENDOR), "Pen", "3.50", 10)
        session = self.client.session
        session["cart"] = {str(product.pk): 3}
        session.save()
        cart = Cart(type("Request", (), {"session": self.client.session})())
        self.assertEqual(list(cart)[0]["total"], Decimal("10.50"))

    def test_checkout_creates_order_and_clears_cart(self):
        """Checkout reduces stock, creates an order and empties the cart."""
        product = make_product(make_user("vendor", User.Role.VENDOR), stock=5)
        make_user("buyer", User.Role.BUYER)
        self.client.login(username="buyer", password=PASSWORD)
        self.client.post(reverse("cart_add", args=[product.pk]), {"quantity": 2})
        self.client.post(reverse("checkout"))
        product.refresh_from_db()
        self.assertEqual(product.stock, 3)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(self.client.session["cart"], {})


class ReviewTests(TestCase):
    """Reviews: buyers write them, vendors only read them, duplicates are allowed."""

    def setUp(self):
        """Create a vendor, a buyer and a product."""
        self.vendor = make_user("vendor", User.Role.VENDOR)
        self.buyer = make_user("buyer", User.Role.BUYER)
        self.product = make_product(self.vendor)
        self.url = reverse("review_create", args=[self.product.pk])

    def test_vendor_cannot_review(self):
        """A vendor cannot open or submit the review form."""
        self.client.login(username="vendor", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {"rating": 5, "comment": "Mine"}).status_code, 403)
        self.assertEqual(Review.objects.count(), 0)

    def test_buyer_can_leave_several_reviews_on_same_product(self):
        """A second review on the same product must save without an error."""
        self.client.login(username="buyer", password=PASSWORD)
        self.client.post(self.url, {"rating": 4, "comment": "First"})
        response = self.client.post(self.url, {"rating": 5, "comment": "Second"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Review.objects.filter(product=self.product, buyer=self.buyer).count(), 2)

    def test_verified_flag_depends_on_purchase(self):
        """Reviews are unverified before a purchase and verified afterwards."""
        self.client.login(username="buyer", password=PASSWORD)
        self.client.post(self.url, {"rating": 3, "comment": "Before buying"})
        order = Order.objects.create(buyer=self.buyer, total=Decimal("10.00"))
        OrderItem.objects.create(order=order, product=self.product, product_name="Book",
                                 unit_price=Decimal("10.00"), quantity=1)
        self.client.post(self.url, {"rating": 5, "comment": "After buying"})
        first = Review.objects.get(comment="Before buying")
        second = Review.objects.get(comment="After buying")
        self.assertFalse(first.verified_purchase)
        self.assertTrue(second.verified_purchase)


class ProductListingTests(TestCase):
    """Products are ordered, searchable and paginated."""

    def setUp(self):
        """Create 30 products in non-alphabetical creation order."""
        vendor = make_user("vendor", User.Role.VENDOR)
        store = Store.objects.create(owner=vendor, name="Big store")
        for number in range(30, 0, -1):
            Product.objects.create(store=store, name=f"Item {number:02d}", price="5.00", stock=1)

    def test_products_sorted_alphabetically_and_paginated(self):
        """The first page shows 12 products starting with the alphabetically first."""
        page = self.client.get(reverse("home")).context["page_obj"]
        names = [product.name for product in page]
        self.assertEqual(len(names), 12)
        self.assertEqual(names, sorted(names))
        self.assertEqual(names[0], "Item 01")
        self.assertEqual(page.paginator.num_pages, 3)

    def test_search_filters_products(self):
        """Searching narrows the list to matching products."""
        page = self.client.get(reverse("home"), {"q": "Item 07"}).context["page_obj"]
        self.assertEqual([product.name for product in page], ["Item 07"])


class VendorReviewsPageTests(TestCase):
    """Vendors get a Reviews menu item listing only their own reviewed products."""

    def setUp(self):
        """Two vendors; one reviewed and one unreviewed product for the first."""
        self.vendor = make_user("vendor", User.Role.VENDOR)
        self.other = make_user("vendor2", User.Role.VENDOR)
        self.buyer = make_user("buyer", User.Role.BUYER)
        self.reviewed = make_product(self.vendor, "Reviewed")
        self.unreviewed = Product.objects.create(
            store=self.reviewed.store, name="Silent", price="3.00", stock=1
        )
        self.foreign = make_product(self.other, "Foreign")
        Review.objects.create(product=self.reviewed, buyer=self.buyer, rating=4, comment="Older")
        Review.objects.create(product=self.reviewed, buyer=self.buyer, rating=5, comment="Newer")
        Review.objects.create(product=self.foreign, buyer=self.buyer, rating=1, comment="Not mine")
        self.url = reverse("vendor_reviews")

    def test_only_own_reviews_newest_first(self):
        """Other vendors' reviews are excluded and the newest review comes first."""
        self.client.login(username="vendor", password=PASSWORD)
        reviews = list(self.client.get(self.url).context["page_obj"])
        self.assertEqual([r.comment for r in reviews], ["Newer", "Older"])

    def test_page_shows_product_and_store(self):
        """Each review names its product and store; unreviewed products are not listed."""
        self.client.login(username="vendor", password=PASSWORD)
        html = self.client.get(self.url).content.decode()
        self.assertIn("Reviewed", html)
        self.assertIn(self.reviewed.store.name, html)
        self.assertNotIn("Silent", html)
        self.assertNotIn("Not mine", html)

    def test_buyer_and_guest_blocked(self):
        """Buyers receive 403 and guests are sent to log in."""
        self.client.login(username="buyer", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_vendor_menu_order(self):
        """My Stores comes before Products in the vendor menu."""
        self.client.login(username="vendor", password=PASSWORD)
        html = self.client.get(reverse("home")).content.decode()
        nav = html[html.index('class="nav-links"'):]
        self.assertLess(nav.index(">My Stores<"), nav.index(">Products<"))
        self.assertIn(">Reviews<", html)


class BrowseVendorsAndStoresTests(TestCase):
    """Buyers and vendors can click from vendors to stores to products."""

    def setUp(self):
        """A vendor with a store and product, plus a vendor with no store."""
        self.vendor = make_user("vendor", User.Role.VENDOR)
        make_user("idle", User.Role.VENDOR)
        self.buyer = make_user("buyer", User.Role.BUYER)
        self.product = make_product(self.vendor, "Widget")
        self.store = self.product.store

    def test_buyer_menu_has_vendors_and_stores(self):
        """The buyer menu links to Vendors and Stores."""
        self.client.login(username="buyer", password=PASSWORD)
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn(reverse("vendor_list"), html)
        self.assertIn(reverse("browse_stores"), html)

    def test_click_through_vendor_to_store_to_product(self):
        """Vendor list -> vendor's stores -> store's products."""
        self.client.login(username="buyer", password=PASSWORD)
        vendors = self.client.get(reverse("vendor_list"))
        self.assertContains(vendors, reverse("vendor_detail", args=[self.vendor.pk]))
        self.assertNotContains(vendors, "idle")
        stores = self.client.get(reverse("vendor_detail", args=[self.vendor.pk]))
        self.assertContains(stores, reverse("store_detail", args=[self.store.pk]))
        self.assertContains(self.client.get(reverse("store_detail", args=[self.store.pk])), "Widget")

    def test_vendor_can_browse_too(self):
        """Vendors may also open the Vendors and Stores pages."""
        self.client.login(username="vendor", password=PASSWORD)
        self.assertEqual(self.client.get(reverse("browse_stores")).status_code, 200)
        self.assertEqual(self.client.get(reverse("store_detail", args=[self.store.pk])).status_code, 200)

    def test_unknown_ids_are_404(self):
        """Missing stores and non-vendor users give 404."""
        self.assertEqual(self.client.get(reverse("store_detail", args=[9999])).status_code, 404)
        self.assertEqual(self.client.get(reverse("vendor_detail", args=[self.buyer.pk])).status_code, 404)
