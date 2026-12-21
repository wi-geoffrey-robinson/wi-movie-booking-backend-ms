from django.db import models

from .movie import Movie
from .actor import Actor


class MovieActor(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    actor = models.ForeignKey(Actor, on_delete=models.CASCADE)
    character_name = models.CharField(max_length=255, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["movie", "actor"], name="uniq_movie_actor"
            ),
        ]

    def __str__(self):
        return f"{self.actor} in {self.movie}"
