"""Permission classes for the web API."""

from rest_framework.permissions import BasePermission


class IsVendor(BasePermission):
    """Allow only authenticated users whose account type is Vendor."""

    message = "Only vendor accounts can do this."

    def has_permission(self, request, view):
        """Return True for logged-in vendor accounts."""
        user = request.user
        return bool(user and user.is_authenticated and getattr(user, "is_vendor", False))
