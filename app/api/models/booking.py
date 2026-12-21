from django.db import models

from .user import User
from .show import Show


class Booking(models.Model):
    class Status(models.TextChoices):
        HELD = "HELD", "Held"
        CONFIRMED = "CONFIRMED", "Confirmed"

    user = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="bookings"
    )
    show = models.ForeignKey(
        Show, on_delete=models.PROTECT, related_name="bookings"
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.HELD
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["user", "-created_at"], name="booking_user_created_idx"
            ),
            models.Index(
                fields=["status", "created_at"],
                name="booking_status_created_idx",
            ),
        ]

    def __str__(self):
        return f"Booking {self.pk} ({self.status})"
