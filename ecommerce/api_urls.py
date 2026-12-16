"""URL patterns for the REST API (mounted under /api/)."""

from django.urls import path

from . import api_views

urlpatterns = [
    path("stores/", api_views.StoreListCreateAPIView.as_view(), name="api_store_list"),
    path("vendors/", api_views.VendorListAPIView.as_view(), name="api_vendors"),
    path("vendors/<int:vendor_id>/stores/", api_views.VendorStoreListAPIView.as_view(), name="api_vendor_stores"),
    path("stores/<int:store_id>/products/", api_views.StoreProductListCreateAPIView.as_view(), name="api_store_products"),
    path("reviews/", api_views.ReviewListAPIView.as_view(), name="api_reviews"),
]
