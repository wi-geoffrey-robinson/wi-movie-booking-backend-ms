from django.db import models

from .movie import Movie
from .director import Director


class MovieDirector(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    director = models.ForeignKey(Director, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["movie", "director"], name="uniq_movie_director"
            ),
        ]

    def __str__(self):
        return f"{self.director} directed {self.movie}"
