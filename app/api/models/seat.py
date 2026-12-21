from django.db import models

from .screen import Screen


class Seat(models.Model):
    class SeatType(models.TextChoices):
        REGULAR = "REGULAR", "Regular"
        PREMIUM = "PREMIUM", "Premium"

    screen = models.ForeignKey(
        Screen, on_delete=models.CASCADE, related_name="seats"
    )
    row = models.CharField(max_length=3)
    number = models.PositiveSmallIntegerField()
    seat_type = models.CharField(
        max_length=10, choices=SeatType.choices, default=SeatType.REGULAR
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["screen", "row", "number"], name="uniq_seat_per_screen"
            ),
        ]

    def __str__(self):
        return f"{self.row}{self.number}"
