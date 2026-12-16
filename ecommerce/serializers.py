"""Django REST framework serializers that define how model data is represented."""

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Product, Review, Store

User = get_user_model()


class VendorSerializer(serializers.ModelSerializer):
    """Represent a vendor so clients can find the vendor IDs used by the store endpoints."""

    store_count = serializers.IntegerField(source="stores.count", read_only=True)

    class Meta:
        """Only public, non-sensitive fields are exposed."""

        model = User
        fields = ["id", "username", "store_count"]
        read_only_fields = fields


class StoreSerializer(serializers.ModelSerializer):
    """Represent a store; the owning vendor is set by the server, never the client."""

    vendor = serializers.PrimaryKeyRelatedField(source="owner", read_only=True)
    vendor_name = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        """Fields exposed through the API."""

        model = Store
        fields = ["id", "vendor", "vendor_name", "name", "description"]
        read_only_fields = ["id"]


class ProductSerializer(serializers.ModelSerializer):
    """Represent a product; its store comes from the URL, not the request body."""

    store = serializers.PrimaryKeyRelatedField(read_only=True)
    store_name = serializers.CharField(source="store.name", read_only=True)

    class Meta:
        """Fields exposed through the API."""

        model = Product
        fields = ["id", "store", "store_name", "name", "description", "price", "stock"]
        read_only_fields = ["id"]


class ReviewSerializer(serializers.ModelSerializer):
    """Read-only representation of a review, including its verified status."""

    product_name = serializers.CharField(source="product.name", read_only=True)
    store = serializers.PrimaryKeyRelatedField(source="product.store", read_only=True)
    store_name = serializers.CharField(source="product.store.name", read_only=True)
    buyer = serializers.CharField(source="buyer.username", read_only=True)

    class Meta:
        """Fields exposed through the API (all read only)."""

        model = Review
        fields = [
            "id", "product", "product_name", "store", "store_name", "buyer",
            "rating", "comment", "verified_purchase", "created_at",
        ]
        read_only_fields = fields
