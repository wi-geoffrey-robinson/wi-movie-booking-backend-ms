from django.db import models

from .theatre import Theatre


class Screen(models.Model):
    theatre = models.ForeignKey(
        Theatre, on_delete=models.CASCADE, related_name="screens"
    )
    name = models.CharField(max_length=100)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["theatre", "name"], name="uniq_screen_per_theatre"
            ),
        ]

    def __str__(self):
        return f"{self.theatre.name} - {self.name}"
