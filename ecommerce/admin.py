"""Register eCommerce models in Django's administration site."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Order, OrderItem, Product, Review, Store, User


@admin.register(User)
class EcommerceUserAdmin(UserAdmin):
    """Display the custom role field when managing users in Admin."""

    fieldsets = UserAdmin.fieldsets + (("eCommerce role", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("eCommerce role", {"fields": ("role",)}),)
    list_display = ("username", "email", "role", "is_staff", "is_active")


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    """Provide searchable store administration."""

    list_display = ("name", "owner", "created_at")
    search_fields = ("name", "owner__username")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """Provide searchable product and stock administration."""

    list_display = ("name", "store", "price", "stock")
    search_fields = ("name", "store__name")


class OrderItemInline(admin.TabularInline):
    """Show purchased order lines inside the order admin page."""

    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """Provide read-friendly order administration."""

    list_display = ("id", "buyer", "total", "created_at")
    inlines = [OrderItemInline]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Allow staff to inspect product reviews and verification status."""

    list_display = ("product", "buyer", "rating", "verified_purchase", "created_at")
    readonly_fields = ("verified_purchase",)
