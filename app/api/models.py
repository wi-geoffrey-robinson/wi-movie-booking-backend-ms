from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user. Extends AbstractUser so passwords are hashed and Django auth works."""

    email = models.EmailField(unique=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.username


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


class Actor(models.Model):
    name = models.CharField(max_length=255)
    birth_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Director(models.Model):
    name = models.CharField(max_length=255)
    birth_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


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
