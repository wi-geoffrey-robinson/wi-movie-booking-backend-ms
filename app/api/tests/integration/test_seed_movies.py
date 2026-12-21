import pytest
from django.core.management import call_command

from api.models import Actor, Director, Movie, MovieActor, MovieDirector


@pytest.mark.django_db
class TestSeedMovies:
    def test_creates_movies_with_cast_and_directors(self):
        call_command("seed_movies")
        assert Movie.objects.count() >= 21  # enough for 3 pages of 10
        nolan = Director.objects.get(name="Christopher Nolan")
        assert nolan.movies.count() == 3
        assert Actor.objects.get(name="Aamir Khan").movies.count() == 3
        assert not Movie.objects.filter(language="").exists()

    def test_is_idempotent(self):
        call_command("seed_movies")
        counts = (
            Movie.objects.count(),
            Actor.objects.count(),
            Director.objects.count(),
            MovieActor.objects.count(),
            MovieDirector.objects.count(),
        )
        call_command("seed_movies")
        assert counts == (
            Movie.objects.count(),
            Actor.objects.count(),
            Director.objects.count(),
            MovieActor.objects.count(),
            MovieDirector.objects.count(),
        )
