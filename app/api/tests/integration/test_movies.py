import datetime

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Actor, Director, Movie, MovieActor, MovieDirector
from api.views import movies as movies_view


class FakeMovieCache:
    """In-memory stand-in for MovieBaseCacheHandler (no Redis needed)."""

    store = {}
    invalidated = 0
    broken = False

    def __init__(self, page, page_size=20, filters=None):
        self.key = (page, page_size, tuple(sorted((filters or {}).items())))

    def get_configuration(self):
        if self.broken:
            raise ConnectionError("redis is down")
        return self.store.get(self.key)

    def set_configuration(self, content=None):
        if self.broken:
            raise ConnectionError("redis is down")
        self.store[self.key] = content

    @classmethod
    def invalidate_all(cls):
        cls.store.clear()
        cls.invalidated += 1


@pytest.fixture(autouse=True)
def fake_cache(monkeypatch):
    FakeMovieCache.store = {}
    FakeMovieCache.invalidated = 0
    FakeMovieCache.broken = False
    monkeypatch.setattr(movies_view, "MovieBaseCacheHandler", FakeMovieCache)
    monkeypatch.setattr("api.signals.MovieBaseCacheHandler", FakeMovieCache)
    return FakeMovieCache


@pytest.fixture
def api_client():
    return APIClient()


def make_movie(n, **kwargs):
    defaults = dict(
        title=f"Movie {n:02d}",
        description="d",
        release_date=datetime.date(2020, 1, 1) + datetime.timedelta(days=n),
        duration_minutes=120,
        language="Hindi",
        status=Movie.Status.PUBLISHED,
    )
    defaults.update(kwargs)
    return Movie.objects.create(**defaults)


@pytest.fixture
def movies(db):
    return [make_movie(n) for n in range(1, 26)]  # 25 movies


@pytest.mark.django_db
class TestPagination:
    def test_first_page_shape(self, api_client, movies):
        response = api_client.get(reverse("movie-list"), {"page_size": 10})
        data = response.json()
        assert response.status_code == status.HTTP_200_OK
        assert data["count"] == 25
        assert len(data["results"]) == 10
        assert data["previous"] is None
        assert "page=2" in data["next"]
        # newest release first
        assert data["results"][0]["title"] == "Movie 25"

    def test_last_page_has_remainder_and_no_next(self, api_client, movies):
        data = api_client.get(
            reverse("movie-list"), {"page_size": 10, "page": 3}
        ).json()
        assert len(data["results"]) == 5
        assert data["next"] is None
        assert "page=2" in data["previous"]

    def test_default_page_has_10_entries(self, api_client, movies):
        data = api_client.get(reverse("movie-list")).json()
        assert len(data["results"]) == 10
        assert data["count"] == 25

    @pytest.mark.parametrize("requested", [11, 50, 1000])
    def test_page_size_above_10_is_capped_to_10(
        self, api_client, movies, requested
    ):
        data = api_client.get(
            reverse("movie-list"), {"page_size": requested}
        ).json()
        assert len(data["results"]) == 10

    def test_page_size_can_be_lowered(self, api_client, movies):
        data = api_client.get(reverse("movie-list"), {"page_size": 5}).json()
        assert len(data["results"]) == 5

    def test_oversized_requests_share_one_cache_entry(
        self, api_client, movies, fake_cache
    ):
        api_client.get(reverse("movie-list"), {"page_size": 50})
        response = api_client.get(reverse("movie-list"), {"page_size": 1000})
        assert response["X-Cache"] == "HIT"
        assert len(fake_cache.store) == 1

    def test_out_of_range_page_is_404_and_not_cached(
        self, api_client, movies, fake_cache
    ):
        response = api_client.get(reverse("movie-list"), {"page": 99})
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert fake_cache.store == {}

    def test_inactive_movies_are_hidden(self, api_client, movies):
        make_movie(99, is_active=False)
        assert api_client.get(reverse("movie-list")).json()["count"] == 25


@pytest.mark.django_db
class TestCaching:
    def test_second_request_is_a_hit_with_no_queries(
        self, api_client, movies, django_assert_num_queries
    ):
        first = api_client.get(reverse("movie-list"), {"page_size": 10})
        assert first["X-Cache"] == "MISS"
        with django_assert_num_queries(0):
            second = api_client.get(reverse("movie-list"), {"page_size": 10})
        assert second["X-Cache"] == "HIT"
        assert second.json() == first.json()

    def test_hit_rebuilds_links_for_the_requested_page(
        self, api_client, movies
    ):
        params = {"page_size": 10, "page": 2}
        miss = api_client.get(reverse("movie-list"), params)
        hit = api_client.get(reverse("movie-list"), params)
        assert (miss["X-Cache"], hit["X-Cache"]) == ("MISS", "HIT")
        assert hit.json() == miss.json()  # a hit returns the same links
        data = hit.json()
        assert "page=3" in data["next"]
        assert (
            "page=" not in data["previous"]
        )  # the page 1 link has no page param

    def test_different_filters_are_cached_separately(self, api_client, movies):
        api_client.get(reverse("movie-list"))
        response = api_client.get(reverse("movie-list"), {"language": "Tamil"})
        assert response["X-Cache"] == "MISS"
        assert response.json()["count"] == 0

    def test_cache_failure_falls_back_to_the_database(
        self, api_client, movies, fake_cache
    ):
        fake_cache.broken = True
        response = api_client.get(reverse("movie-list"))
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["count"] == 25

    def test_handler_that_cannot_be_built_falls_back_to_the_database(
        self, api_client, movies, monkeypatch
    ):
        def explode(*args, **kwargs):
            raise ConnectionError("cannot reach redis")

        monkeypatch.setattr(movies_view, "MovieBaseCacheHandler", explode)
        response = api_client.get(reverse("movie-list"))
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["count"] == 25

    def test_saving_a_movie_invalidates_the_cache(
        self,
        api_client,
        movies,
        fake_cache,
        django_capture_on_commit_callbacks,
    ):
        api_client.get(reverse("movie-list"))
        assert fake_cache.store
        with django_capture_on_commit_callbacks(execute=True):
            make_movie(100)
        assert fake_cache.invalidated >= 1
        assert fake_cache.store == {}


@pytest.mark.django_db
class TestFilters:
    def test_filter_by_actor_and_director(self, api_client, movies):
        actor = Actor.objects.create(name="A")
        director = Director.objects.create(name="D")
        MovieActor.objects.create(movie=movies[0], actor=actor)
        MovieActor.objects.create(movie=movies[1], actor=actor)
        MovieDirector.objects.create(movie=movies[1], director=director)

        by_actor = api_client.get(
            reverse("movie-list"), {"actor": actor.id}
        ).json()
        assert by_actor["count"] == 2
        both = api_client.get(
            reverse("movie-list"), {"actor": actor.id, "director": director.id}
        ).json()
        assert [m["title"] for m in both["results"]] == ["Movie 02"]

    def test_language_filter_is_case_insensitive(self, api_client, movies):
        make_movie(50, language="Tamil")
        data = api_client.get(
            reverse("movie-list"), {"language": "tamil"}
        ).json()
        assert data["count"] == 1

    def test_ordering(self, api_client, movies):
        data = api_client.get(
            reverse("movie-list"), {"ordering": "title"}
        ).json()
        assert data["results"][0]["title"] == "Movie 01"

    @pytest.mark.parametrize(
        "params",
        [{"actor": "abc"}, {"director": "0"}, {"ordering": "password"}],
    )
    def test_invalid_filters_return_400(self, api_client, movies, params):
        response = api_client.get(reverse("movie-list"), params)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
