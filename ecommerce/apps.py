"""Application configuration for the eCommerce app."""

from django.apps import AppConfig
from django.db.models.signals import post_migrate


def create_role_groups(sender, **kwargs):
    """Create the Vendors and Buyers groups and attach their model permissions.

    Runs after every ``migrate`` so a fresh database always has the groups that
    the registration view assigns users to.
    """
    from django.contrib.auth.management import create_permissions
    from django.contrib.auth.models import Group, Permission
    from django.contrib.contenttypes.management import create_contenttypes

    from .permissions import GROUP_PERMISSIONS

    using = kwargs.get("using", "default")
    # Make sure the content types and permissions exist before we look them up.
    create_contenttypes(sender, verbosity=0, using=using)
    create_permissions(sender, verbosity=0, using=using)

    for group_name, codenames in GROUP_PERMISSIONS.items():
        group, _ = Group.objects.using(using).get_or_create(name=group_name)
        permissions = Permission.objects.using(using).filter(
            content_type__app_label="ecommerce", codename__in=codenames
        )
        group.permissions.set(permissions)


class EcommerceConfig(AppConfig):
    """Configure the eCommerce application and its default primary key."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "ecommerce"

    def ready(self):
        """Create the role groups and permissions after migrations run."""
        post_migrate.connect(create_role_groups, sender=self)
