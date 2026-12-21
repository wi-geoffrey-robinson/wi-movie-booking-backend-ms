from django.db import models

from .movie import Movie
from .screen import Screen


class Show(models.Model):
    movie = models.ForeignKey(
        Movie, on_delete=models.CASCADE, related_name="shows"
    )
    screen = models.ForeignKey(
        Screen, on_delete=models.CASCADE, related_name="shows"
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    base_price = models.DecimalField(max_digits=8, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["movie", "start_time"], name="show_movie_start_idx"
            ),
            models.Index(
                fields=["screen", "start_time"], name="show_screen_start_idx"
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["screen", "start_time"], name="uniq_show_screen_start"
            ),
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="show_end_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.movie} @ {self.start_time:%Y-%m-%d %H:%M}"
