"""Template context helpers shared by all rendered pages."""


def cart_count(request):
    """Expose the session cart's item count; vendors have no cart so get zero."""
    user = request.user
    if user.is_authenticated and user.is_vendor:
        return {"cart_count": 0}
    cart = request.session.get("cart", {})
    return {"cart_count": sum(cart.values())}
