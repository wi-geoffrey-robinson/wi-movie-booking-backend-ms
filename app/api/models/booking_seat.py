from django.db import models

from .booking import Booking
from .show import Show
from .seat import Seat


class BookingSeat(models.Model):
    booking = models.ForeignKey(
        Booking, on_delete=models.CASCADE, related_name="booking_seats"
    )
    # show is denormalised from booking so the DB can enforce one sale per seat.
    show = models.ForeignKey(
        Show, on_delete=models.PROTECT, related_name="booking_seats"
    )
    seat = models.ForeignKey(
        Seat, on_delete=models.PROTECT, related_name="booking_seats"
    )
    price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["show", "seat"], name="uniq_seat_per_show"
            ),
        ]

    def __str__(self):
        return f"{self.seat} for show {self.show_id}"
