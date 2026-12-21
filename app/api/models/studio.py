from django.db import models


class Studio(models.Model):
    """A production studio. Studio accounts act on its behalf."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        SUSPENDED = "SUSPENDED", "Suspended"

    name = models.CharField(max_length=255)
    legal_name = models.CharField(max_length=255, blank=True)
    contact_email = models.EmailField()
    registration_number = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
