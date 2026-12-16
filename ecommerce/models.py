"""Database models for the eCommerce application."""

from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class User(AbstractUser):
    """Application user with an explicit buyer or vendor role."""

    class Role(models.TextChoices):
        """The roles available to registered customers."""

        BUYER = "BUYER", "Buyer"
        VENDOR = "VENDOR", "Vendor"

    email = models.EmailField(
        "email address",
        unique=True,
        error_messages={"unique": "An account with that email address already exists."},
    )
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.BUYER,
        help_text="Determines whether this account shops or manages stores.",
    )

    @property
    def is_vendor(self):
        """Return True when the account is a vendor account."""
        return self.role == self.Role.VENDOR

    @property
    def is_buyer(self):
        """Return True when the account is a buyer account."""
        return self.role == self.Role.BUYER


class Store(models.Model):
    """A vendor-owned storefront containing products."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stores")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Order stores alphabetically and add a store-management permission."""

        ordering = ["name"]
        permissions = [("manage_store", "Can manage own store")]

    def __str__(self):
        """Return the store's display name."""
        return self.name


class Product(models.Model):
    """A product listed by a vendor in a store."""

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name="products")
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    stock = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Always list products alphabetically so large catalogues are easy to scan."""

        ordering = ["name", "pk"]

    def __str__(self):
        """Return the product's display name."""
        return self.name


class Order(models.Model):
    """A buyer's completed purchase."""

    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    created_at = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    def __str__(self):
        """Return a readable order identifier."""
        return f"Order #{self.pk} - {self.buyer.username}"


class OrderItem(models.Model):
    """A snapshot of one product and its price within an order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    product_name = models.CharField(max_length=160)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()

    @property
    def line_total(self):
        """Calculate the item's subtotal using its purchase-time price."""
        return self.unit_price * self.quantity


class Review(models.Model):
    """A buyer's rating and written feedback for a product."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField()
    verified_purchase = models.BooleanField(default=False, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Show newest feedback first.

        A buyer may review the same product more than once (for example after a
        later purchase), so there is deliberately no unique constraint on
        (product, buyer). Each review has its own auto-incrementing primary key.
        """

        ordering = ["-created_at", "-pk"]

    def __str__(self):
        """Identify the reviewed product and reviewer."""
        return f"{self.product} review by {self.buyer}"
