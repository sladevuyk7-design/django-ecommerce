"""Unique emails, alphabetical ordering and multiple reviews per buyer/product."""
from django.db import migrations, models


class Migration(migrations.Migration):
    """Apply the review feedback changes to the existing schema."""

    dependencies = [
        ("ecommerce", "0001_initial"),
    ]

    operations = [
        # A buyer may leave more than one review for a product.
        migrations.AlterUniqueTogether(
            name="review",
            unique_together=set(),
        ),
        migrations.AlterModelOptions(
            name="review",
            options={"ordering": ["-created_at", "-pk"]},
        ),
        # Alphabetical ordering so products and stores are easy to find.
        migrations.AlterModelOptions(
            name="product",
            options={"ordering": ["name", "pk"]},
        ),
        migrations.AlterModelOptions(
            name="store",
            options={
                "ordering": ["name"],
                "permissions": [("manage_store", "Can manage own store")],
            },
        ),
        # Email addresses must be unique (invoices and password resets rely on them).
        migrations.AlterField(
            model_name="user",
            name="email",
            field=models.EmailField(
                error_messages={"unique": "An account with that email address already exists."},
                max_length=254,
                unique=True,
                verbose_name="email address",
            ),
        ),
    ]
