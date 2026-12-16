"""Views for browsing, vendor management, the session cart, checkout and reviews."""

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.core.mail import EmailMessage
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import ProtectedError, Q, RestrictedError
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404, redirect, render

from .cart import Cart
from .functions.jsonplaceholder import get_posts
from .forms import ProductForm, RegisterForm, ReviewForm, StoreForm
from .models import Order, OrderItem, Product, Review, Store
from .permissions import (
    BUYER_GROUP,
    VENDOR_GROUP,
    buyer_required,
    not_vendor,
    require_perm,
    vendor_required,
)

PRODUCTS_PER_PAGE = 12
REVIEWS_PER_PAGE = 20

User = get_user_model()

# Sort keys offered on the product list: key -> (label, order_by fields).
SORT_OPTIONS = {
    "name": ("Name (A-Z)", ["name", "pk"]),
    "name_desc": ("Name (Z-A)", ["-name", "-pk"]),
    "price_asc": ("Price (low to high)", ["price", "name"]),
    "price_desc": ("Price (high to low)", ["-price", "name"]),
    "newest": ("Newest first", ["-created_at", "-pk"]),
}


def home(request):
    """List products from all stores with search, store filter, sorting and paging."""
    products = Product.objects.select_related("store").prefetch_related("reviews__buyer")

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(store__name__icontains=query)
        )

    store_id = request.GET.get("store", "")
    if store_id.isdigit():
        products = products.filter(store_id=int(store_id))

    sort = request.GET.get("sort", "name")
    if sort not in SORT_OPTIONS:
        sort = "name"
    products = products.order_by(*SORT_OPTIONS[sort][1])

    page_obj = Paginator(products, PRODUCTS_PER_PAGE).get_page(request.GET.get("page"))

    # Keep the active filters in the pagination links.
    params = request.GET.copy()
    params.pop("page", None)

    return render(request, "ecommerce/home.html", {
        "page_obj": page_obj,
        "stores": Store.objects.order_by("name"),
        "sort_options": [(key, value[0]) for key, value in SORT_OPTIONS.items()],
        "query": query,
        "selected_store": store_id,
        "selected_sort": sort,
        "querystring": params.urlencode(),
    })


def register(request):
    """Register a buyer or vendor and assign the matching Django group."""
    if request.user.is_authenticated:
        return redirect("home")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                group_name = VENDOR_GROUP if user.is_vendor else BUYER_GROUP
                group, _ = Group.objects.get_or_create(name=group_name)
                user.groups.add(group)
            login(request, user)
            messages.success(request, "Your account has been created.")
            return redirect("home")
    else:
        form = RegisterForm()
    return render(request, "ecommerce/form.html", {"form": form, "title": "Register"})


@vendor_required
def store_list(request):
    """Vendor dashboard: the vendor's own stores and products (reviews have their own page)."""
    stores = Store.objects.filter(owner=request.user).prefetch_related("products")
    return render(request, "ecommerce/store_list.html", {"stores": stores})


@vendor_required
def vendor_reviews(request):
    """Show the signed-in vendor the reviews left on their own products, newest first.

    Only products that actually have reviews appear, so the vendor does not
    have to scan the whole catalogue. Each review names its product and store.
    Reviews of other vendors' products are never included.
    """
    reviews = Review.objects.select_related("product__store", "buyer").filter(
        product__store__owner=request.user
    )  # Review.Meta.ordering already puts the newest first.

    store_id = request.GET.get("store", "")
    if store_id.isdigit():
        reviews = reviews.filter(product__store_id=int(store_id))

    page_obj = Paginator(reviews, REVIEWS_PER_PAGE).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "ecommerce/vendor_reviews.html", {
        "page_obj": page_obj,
        "stores": Store.objects.filter(owner=request.user),
        "selected_store": store_id,
        "querystring": params.urlencode(),
    })


def vendor_list(request):
    """Public directory of vendors that own at least one store."""
    vendors = (
        User.objects.filter(role=User.Role.VENDOR, stores__isnull=False)
        .distinct()
        .order_by("username")
    )
    return render(request, "ecommerce/vendor_list.html", {"vendors": vendors})


def vendor_detail(request, pk):
    """List the stores of one vendor, each linking through to its products."""
    vendor = get_object_or_404(User, pk=pk, role=User.Role.VENDOR)
    stores = vendor.stores.order_by("name")
    return render(request, "ecommerce/vendor_detail.html", {"vendor": vendor, "stores": stores})


def browse_stores(request):
    """Public list of every store with its vendor, linking to the store's products."""
    stores = Store.objects.select_related("owner").order_by("name")
    return render(request, "ecommerce/browse_stores.html", {"stores": stores})


def store_detail(request, pk):
    """Show the products available in one store (paged)."""
    store = get_object_or_404(Store.objects.select_related("owner"), pk=pk)
    products = store.products.prefetch_related("reviews__buyer").order_by("name", "pk")
    page_obj = Paginator(products, PRODUCTS_PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "ecommerce/store_detail.html", {"store": store, "page_obj": page_obj})


@vendor_required
def store_create(request):
    """Create a store for the signed-in vendor."""
    require_perm(request.user, "ecommerce.add_store")
    form = StoreForm(request.POST or None)
    if form.is_valid():
        store = form.save(commit=False)
        store.owner = request.user
        store.save()
        messages.success(request, "Store created.")
        return redirect("store_list")
    return render(request, "ecommerce/form.html", {"form": form, "title": "Create store"})


@vendor_required
def store_edit(request, pk):
    """Update a store only when it belongs to the current user."""
    require_perm(request.user, "ecommerce.change_store")
    store = get_object_or_404(Store, pk=pk)
    if store.owner_id != request.user.id:
        raise PermissionDenied("You cannot edit another vendor's store.")
    form = StoreForm(request.POST or None, instance=store)
    if form.is_valid():
        form.save()
        messages.success(request, "Store updated.")
        return redirect("store_list")
    return render(request, "ecommerce/form.html", {"form": form, "title": "Edit store"})


@vendor_required
def store_delete(request, pk):
    """Delete a vendor-owned store after confirmation."""
    require_perm(request.user, "ecommerce.delete_store")
    store = get_object_or_404(Store, pk=pk)
    if store.owner_id != request.user.id:
        raise PermissionDenied("You cannot delete another vendor's store.")
    if request.method == "POST":
        try:
            store.delete()
            messages.success(request, "Store deleted.")
        except (ProtectedError, RestrictedError):
            messages.error(request, "This store has products that appear in customer orders, so it cannot be deleted.")
        return redirect("store_list")
    return render(request, "ecommerce/confirm_delete.html", {"object": store})


@vendor_required
def product_create(request, store_id):
    """Add a product to a store owned by the current vendor."""
    require_perm(request.user, "ecommerce.add_product")
    store = get_object_or_404(Store, pk=store_id)
    if store.owner_id != request.user.id:
        raise PermissionDenied("You cannot add products to another vendor's store.")
    form = ProductForm(request.POST or None)
    if form.is_valid():
        product = form.save(commit=False)
        product.store = store
        product.save()
        messages.success(request, "Product added.")
        return redirect("store_list")
    return render(request, "ecommerce/form.html", {"form": form, "title": f"Add product to {store.name}"})


@vendor_required
def product_edit(request, pk):
    """Update a product only when its store belongs to the current user."""
    require_perm(request.user, "ecommerce.change_product")
    product = get_object_or_404(Product.objects.select_related("store"), pk=pk)
    if product.store.owner_id != request.user.id:
        raise PermissionDenied("You cannot edit another vendor's product.")
    form = ProductForm(request.POST or None, instance=product)
    if form.is_valid():
        form.save()
        messages.success(request, "Product updated.")
        return redirect("store_list")
    return render(request, "ecommerce/form.html", {"form": form, "title": "Edit product"})


@vendor_required
def product_delete(request, pk):
    """Delete a vendor-owned product after confirmation."""
    require_perm(request.user, "ecommerce.delete_product")
    product = get_object_or_404(Product.objects.select_related("store"), pk=pk)
    if product.store.owner_id != request.user.id:
        raise PermissionDenied("You cannot delete another vendor's product.")
    if request.method == "POST":
        try:
            product.delete()
            messages.success(request, "Product deleted.")
        except (ProtectedError, RestrictedError):
            messages.error(request, "This product appears in customer orders, so it cannot be deleted. Set its stock to 0 instead.")
        return redirect("store_list")
    return render(request, "ecommerce/confirm_delete.html", {"object": product})


@not_vendor
def cart_detail(request):
    """Display the current session shopping cart."""
    return render(request, "ecommerce/cart.html", {"cart": Cart(request)})


@not_vendor
def cart_add(request, product_id):
    """Add a requested product quantity to the session cart."""
    product = get_object_or_404(Product, pk=product_id)
    if request.method == "POST":
        try:
            quantity = max(1, int(request.POST.get("quantity", 1)))
            Cart(request).add(product, quantity)
            messages.success(request, "Product added to cart.")
        except (ValueError, TypeError):
            messages.error(request, "Invalid quantity or insufficient stock.")
    return redirect("cart_detail")


@not_vendor
def cart_remove(request, product_id):
    """Remove a product from the session cart."""
    if request.method == "POST":
        product = get_object_or_404(Product, pk=product_id)
        Cart(request).remove(product)
    return redirect("cart_detail")


@buyer_required
def checkout(request):
    """Create an order, reduce stock, clear the cart and email an invoice."""
    cart = Cart(request)
    rows = list(cart)
    if request.method != "POST" or not rows:
        return render(request, "ecommerce/checkout.html", {"cart": cart})

    with transaction.atomic():
        # Lock the product rows so two buyers cannot take the same last item.
        locked = {
            product.pk: product
            for product in Product.objects.select_for_update().filter(
                pk__in=[row["product"].pk for row in rows]
            )
        }
        for row in rows:
            product = locked.get(row["product"].pk)
            if product is None or row["quantity"] > product.stock:
                messages.error(request, f"Not enough stock for {row['product'].name}.")
                return redirect("cart_detail")

        order = Order.objects.create(buyer=request.user, total=Decimal("0.00"))
        total = Decimal("0.00")
        invoice_lines = [f"Invoice for Order #{order.pk}", ""]
        for row in rows:
            product, quantity = locked[row["product"].pk], row["quantity"]
            product.stock -= quantity
            product.save(update_fields=["stock"])
            item = OrderItem.objects.create(
                order=order, product=product, product_name=product.name,
                unit_price=product.price, quantity=quantity,
            )
            total += item.line_total
            invoice_lines.append(f"{item.product_name} x {quantity}: R{item.line_total}")
        order.total = total
        order.save(update_fields=["total"])

    cart.clear()
    messages.success(request, f"Checkout complete. Your order number is {order.pk}.")
    body = "\n".join(invoice_lines + ["", f"Total: R{total}"])
    if request.user.email:
        try:
            EmailMessage(
                subject=f"Your eCommerce invoice - Order #{order.pk}",
                body=body,
                to=[request.user.email],
            ).send(fail_silently=False)
        except Exception:  # The order is already saved; do not lose it because email failed.
            messages.warning(request, "Your order was saved, but we could not send the invoice email.")
    return render(request, "ecommerce/order_detail.html", {"order": order})


@buyer_required
def review_create(request, product_id):
    """Save a buyer's review; prior purchasers get a verified review.

    Only buyers may create reviews. Vendors can read reviews but never write,
    edit or delete them. A buyer may review the same product more than once.
    """
    require_perm(request.user, "ecommerce.add_review")
    product = get_object_or_404(Product, pk=product_id)
    form = ReviewForm(request.POST or None)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.buyer = request.user
        review.verified_purchase = OrderItem.objects.filter(
            order__buyer=request.user, product=product
        ).exists()
        review.save()
        messages.success(request, "Your review has been saved.")
        return redirect("home")
    return render(request, "ecommerce/form.html", {"form": form, "title": f"Review {product.name}"})


@buyer_required
def order_list(request):
    """List orders belonging to the signed-in buyer."""
    orders = Order.objects.filter(buyer=request.user).prefetch_related("items").order_by("-created_at")
    return render(request, "ecommerce/order_list.html", {"orders": orders})


def external_posts(request):
    """Show sample posts fetched from the external JSONPlaceholder REST API.

    An optional ``?user_id=<n>`` query parameter filters the posts by sample user.
    """
    raw_user_id = request.GET.get("user_id", "").strip()
    user_id = int(raw_user_id) if raw_user_id.isdigit() else None
    posts = get_posts(user_id=user_id)
    return render(request, "ecommerce/external_posts.html", {
        "posts": posts,
        "selected_user_id": user_id,
        "user_ids": range(1, 11),  # JSONPlaceholder has sample users 1-10
    })
