"""Role and permission helpers used to restrict views by account type."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

VENDOR_GROUP = "Vendors"
BUYER_GROUP = "Buyers"

# Django model permissions granted to each group (codenames in the ecommerce app).
GROUP_PERMISSIONS = {
    VENDOR_GROUP: [
        "add_store", "change_store", "delete_store", "view_store", "manage_store",
        "add_product", "change_product", "delete_product", "view_product",
        "view_review",  # vendors may only READ reviews
    ],
    BUYER_GROUP: [
        "view_store", "view_product",
        "add_review", "view_review",
        "add_order", "view_order", "add_orderitem", "view_orderitem",
    ],
}


def vendor_required(view):
    """Allow only logged-in vendors; everyone else receives HTTP 403."""

    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_vendor:
            raise PermissionDenied("This page is only available to vendor accounts.")
        return view(request, *args, **kwargs)

    return wrapper


def buyer_required(view):
    """Allow only logged-in buyers; everyone else receives HTTP 403."""

    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_buyer:
            raise PermissionDenied("This page is only available to buyer accounts.")
        return view(request, *args, **kwargs)

    return wrapper


def not_vendor(view):
    """Allow visitors and buyers to use shopping views; send vendors back home.

    Anonymous visitors may browse and fill a session cart. Vendors do not shop,
    so they are redirected with an explanatory message.
    """

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_vendor:
            messages.info(request, "Vendor accounts do not have a shopping cart.")
            return redirect("home")
        return view(request, *args, **kwargs)

    return wrapper


def require_perm(user, permission):
    """Raise PermissionDenied unless ``user`` holds the given Django permission."""
    if not user.has_perm(permission):
        raise PermissionDenied("You do not have permission to perform this action.")
