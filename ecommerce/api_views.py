"""REST API views: vendors create stores/products, everyone signed in can browse.

Every endpoint requires HTTP Basic authentication (see REST_FRAMEWORK in
settings.py). Write endpoints additionally require a vendor account, the
matching Django model permission and ownership of the store involved.
"""

from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .api_permissions import IsVendor
from .models import Product, Review, Store
from .serializers import ProductSerializer, ReviewSerializer, StoreSerializer, VendorSerializer

User = get_user_model()


class StoreListCreateAPIView(generics.ListCreateAPIView):
    """GET: list all stores (any signed-in user). POST: create a store (vendors only)."""

    serializer_class = StoreSerializer

    def get_permissions(self):
        """Vendors only for POST; any authenticated user for GET."""
        if self.request.method == "POST":
            return [IsAuthenticated(), IsVendor()]
        return [IsAuthenticated()]

    def get_queryset(self):
        """Return stores, optionally filtered with ?vendor=<user id>."""
        stores = Store.objects.select_related("owner")
        vendor_id = self.request.query_params.get("vendor")
        if vendor_id and vendor_id.isdigit():
            stores = stores.filter(owner_id=int(vendor_id))
        return stores

    def create(self, request, *args, **kwargs):
        """Reject attempts to create a store on behalf of a different vendor."""
        vendor_id = request.data.get("vendor")
        if vendor_id not in (None, ""):
            try:
                mismatch = int(vendor_id) != request.user.id
            except (TypeError, ValueError):
                return Response({"error": "vendor must be a numeric user ID."},
                                status=status.HTTP_400_BAD_REQUEST)
            if mismatch:
                return Response({"error": "User ID and vendor ID do not match."},
                                status=status.HTTP_403_FORBIDDEN)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        """Save the store with the authenticated vendor as its owner."""
        if not self.request.user.has_perm("ecommerce.add_store"):
            raise PermissionDenied("You do not have permission to add stores.")
        serializer.save(owner=self.request.user)


class VendorListAPIView(generics.ListAPIView):
    """GET: vendors that own at least one store (buyers and vendors)."""

    serializer_class = VendorSerializer

    def get_queryset(self):
        """Return vendor accounts with stores, alphabetically."""
        return (
            User.objects.filter(role=User.Role.VENDOR, stores__isnull=False)
            .distinct()
            .order_by("username")
        )


class VendorStoreListAPIView(generics.ListAPIView):
    """GET: the stores belonging to one vendor (buyers and vendors)."""

    serializer_class = StoreSerializer

    def get_queryset(self):
        """Return the vendor's stores, or 404 if that user is not a vendor."""
        vendor = get_object_or_404(User, pk=self.kwargs["vendor_id"], role=User.Role.VENDOR)
        return Store.objects.select_related("owner").filter(owner=vendor)


class StoreProductListCreateAPIView(generics.ListCreateAPIView):
    """GET: products in a store (any signed-in user). POST: add a product (store owner)."""

    serializer_class = ProductSerializer

    def get_permissions(self):
        """Vendors only for POST; any authenticated user for GET."""
        if self.request.method == "POST":
            return [IsAuthenticated(), IsVendor()]
        return [IsAuthenticated()]

    def get_store(self):
        """Load the store from the URL or return 404."""
        return get_object_or_404(Store, pk=self.kwargs["store_id"])

    def get_queryset(self):
        """Return the products of the requested store."""
        return Product.objects.select_related("store").filter(store=self.get_store())

    def perform_create(self, serializer):
        """Add the product only if the vendor owns the store and holds the permission."""
        store = self.get_store()
        if store.owner_id != self.request.user.id:
            raise PermissionDenied("You can only add products to your own stores.")
        if not self.request.user.has_perm("ecommerce.add_product"):
            raise PermissionDenied("You do not have permission to add products.")
        serializer.save(store=store)


class ReviewListAPIView(generics.ListAPIView):
    """GET: reviews of the signed-in vendor's own products (vendors only, read only)."""

    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated, IsVendor]

    def get_queryset(self):
        """Return reviews for this vendor's products, optionally ?product=<id>."""
        reviews = Review.objects.select_related("product__store", "buyer").filter(
            product__store__owner=self.request.user
        )
        product_id = self.request.query_params.get("product")
        if product_id and product_id.isdigit():
            reviews = reviews.filter(product_id=int(product_id))
        return reviews
