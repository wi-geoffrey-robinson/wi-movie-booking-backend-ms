from django.contrib.auth.models import (
    AbstractUser,
    UserManager as DjangoUserManager,
)
from django.db import models

from .studio import Studio


class UserManager(DjangoUserManager):
    def create_superuser(
        self, username, email=None, password=None, **extra_fields
    ):
        # createsuperuser must produce an ADMIN, or role and is_staff disagree.
        extra_fields["role"] = User.Role.ADMIN
        return super().create_superuser(
            username, email=email, password=password, **extra_fields
        )


class User(AbstractUser):
    """
    Custom user. Extends AbstractUser so passwords are hashed and Django auth works.

    `role` is the source of truth for Django admin access: ADMIN accounts are
    staff and superusers, every other role is neither. save() keeps the flags
    in line and a database constraint backs it up.
    """

    class Role(models.TextChoices):
        CUSTOMER = "CUSTOMER", "Customer"
        STUDIO = "STUDIO", "Studio"
        ADMIN = "ADMIN", "Admin"

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=10, choices=Role.choices, default=Role.CUSTOMER
    )
    # The studio this account acts on behalf of. Set only for STUDIO accounts.
    studio = models.ForeignKey(
        Studio,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="users",
    )
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    class Meta(AbstractUser.Meta):
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role="ADMIN", is_staff=True)
                | (~models.Q(role="ADMIN") & models.Q(is_staff=False)),
                name="user_is_staff_iff_admin",
            ),
            models.CheckConstraint(
                condition=models.Q(role="STUDIO", studio__isnull=False)
                | (~models.Q(role="STUDIO") & models.Q(studio__isnull=True)),
                name="user_studio_iff_studio_role",
            ),
        ]

    def save(self, *args, **kwargs):
        is_admin = self.role == self.Role.ADMIN
        self.is_staff = is_admin
        self.is_superuser = is_admin
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = {
                *update_fields,
                "is_staff",
                "is_superuser",
            }
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username
