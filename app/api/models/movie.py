from django.db import models


class Movie(models.Model):
    class Certificate(models.TextChoices):
        U = "U", "U"
        UA = "UA", "UA"
        A = "A", "A"

    title = models.CharField(max_length=255)
    description = models.TextField()
    release_date = models.DateField()
    duration_minutes = models.PositiveIntegerField()
    language = models.CharField(max_length=50)
    genre = models.CharField(max_length=100, blank=True)
    certificate = models.CharField(
        max_length=2, choices=Certificate.choices, blank=True
    )
    poster_url = models.URLField(max_length=500, blank=True)
    is_active = models.BooleanField(default=True)
    actors = models.ManyToManyField(
        "Actor", through="MovieActor", related_name="movies"
    )
    directors = models.ManyToManyField(
        "Director", through="MovieDirector", related_name="movies"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title
