import datetime

import pytest

from api.models import Movie, Studio
from api.serializers import MovieUpdateSerializer


@pytest.fixture(autouse=True)
def no_redis(monkeypatch):
    # Saving a movie clears the list cache; keep these tests off Redis.
    monkeypatch.setattr("api.signals._invalidate_movie_pages", lambda: None)


@pytest.fixture
def movie(db):
    studio = Studio.objects.create(name="S", contact_email="s@example.com")
    return Movie.objects.create(
        title="Old title",
        description="d",
        release_date=datetime.date(2026, 1, 1),
        duration_minutes=100,
        language="Hindi",
        studio=studio,
    )


def save(movie, data):
    serializer = MovieUpdateSerializer(movie, data=data, partial=True)
    serializer.is_valid(raise_exception=True)
    return serializer.save()


@pytest.mark.django_db
class TestMovieUpdateSerializer:
    def test_saves_the_change(self, movie):
        save(movie, {"title": "New title"})
        movie.refresh_from_db()
        assert movie.title == "New title"

    def test_status_studio_and_id_cannot_be_changed(self, movie):
        other = Studio.objects.create(name="O", contact_email="o@example.com")
        save(
            movie,
            {
                "status": "PUBLISHED",
                "studio": other.id,
                "id": 999,
                "title": "X",
            },
        )
        movie.refresh_from_db()
        assert movie.status == Movie.Status.DRAFT
        assert movie.studio_id != other.id
        assert movie.id != 999
        assert movie.title == "X"

    @pytest.mark.parametrize(
        "bad",
        [
            {"duration_minutes": 0},
            {"release_date": "nope"},
            {"certificate": "XX"},
            {"title": ""},
        ],
    )
    def test_invalid_values_are_rejected(self, movie, bad):
        serializer = MovieUpdateSerializer(movie, data=bad, partial=True)
        assert not serializer.is_valid()
