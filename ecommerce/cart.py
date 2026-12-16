"""Session-backed shopping cart operations."""

from decimal import Decimal

from .models import Product

SESSION_KEY = "cart"


class Cart:
    """Store product IDs and quantities in the visitor's Django session."""

    def __init__(self, request):
        """Load the cart dictionary from the current request session."""
        self.session = request.session
        self.cart = self.session.setdefault(SESSION_KEY, {})

    def add(self, product, quantity=1):
        """Add quantity units, rejecting quantities greater than stock."""
        key = str(product.pk)
        current = self.cart.get(key, 0)
        new_quantity = current + quantity
        if new_quantity < 1:
            self.remove(product)
            return
        if new_quantity > product.stock:
            raise ValueError("Requested quantity exceeds available stock.")
        self.cart[key] = new_quantity
        self.save()

    def remove(self, product):
        """Remove a product ID from the cart and persist the session."""
        self.cart.pop(str(product.pk), None)
        self.save()

    def clear(self):
        """Empty the cart after a successful checkout."""
        self.session[SESSION_KEY] = {}
        self.cart = self.session[SESSION_KEY]
        self.save()

    def save(self):
        """Mark the session as changed so Django saves the cart."""
        self.session[SESSION_KEY] = self.cart
        self.session.modified = True

    def __iter__(self):
        """Yield existing products with quantities and calculated subtotals."""
        ids = [int(pk) for pk in self.cart.keys()]
        products = Product.objects.filter(pk__in=ids).select_related("store")
        by_id = {product.pk: product for product in products}
        for pk, quantity in self.cart.items():
            product = by_id.get(int(pk))
            if product:
                yield {"product": product, "quantity": quantity, "total": product.price * quantity}

    def __len__(self):
        """Return the total number of product units in the cart."""
        return sum(self.cart.values())

    def get_total_price(self):
        """Return the combined price of all cart rows."""
        return sum((row["total"] for row in self), Decimal("0.00"))
