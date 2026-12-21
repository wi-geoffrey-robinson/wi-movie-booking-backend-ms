import datetime

import pytest
from django.urls import reverse
from rest_framework import status

from api.models import Movie, Studio, User

from .conftest import PASSWORD

URL = "movie-list"


def payload(**overrides):
    data = {
        "title": "Moonlight Run",
        "description": "A short film about a long night.",
        "release_date": "2026-03-01",
        "duration_minutes": 98,
        "language": "Hindi",
        "genre": "Drama",
        "certificate": "UA",
        "poster_url": "https://example.com/poster.jpg",
    }
    data.update(overrides)
    return data


@pytest.fixture(autouse=True)
def no_redis(monkeypatch):
    """The list view reads through the cache handler; keep these tests off Redis."""

    class Off:
        def __init__(self, *a, **k):
            pass

        def get_configuration(self):
            return None

        def set_configuration(self, content=None):
            pass

        @classmethod
        def invalidate_all(cls):
            pass

    monkeypatch.setattr("api.views.movies.MovieBaseCacheHandler", Off)
    monkeypatch.setattr("api.signals.MovieBaseCacheHandler", Off)


@pytest.mark.django_db
class TestWhoCanUpload:
    def test_anonymous_is_refused(self, api_client):
        response = api_client.post(reverse(URL), payload(), format="json")
        assert response.status_code in (401, 403)
        assert Movie.objects.count() == 0

    def test_customer_is_refused(self, api_client):
        customer = User.objects.create_user("c1", "c1@example.com", PASSWORD)
        api_client.force_authenticate(customer)
        response = api_client.post(reverse(URL), payload(), format="json")
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert Movie.objects.count() == 0

    def test_admin_role_is_not_a_studio(self, api_client):
        admin = User.objects.create_user(
            "a1", "a1@example.com", PASSWORD, role=User.Role.ADMIN
        )
        api_client.force_authenticate(admin)
        response = api_client.post(reverse(URL), payload(), format="json")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_suspended_studio_is_refused(self, api_client, make_studio_user):
        user = make_studio_user(status=Studio.Status.SUSPENDED)
        api_client.force_authenticate(user)
        response = api_client.post(reverse(URL), payload(), format="json")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.parametrize(
        "studio_status", [Studio.Status.PENDING, Studio.Status.VERIFIED]
    )
    def test_pending_and_verified_studios_can_upload(
        self, api_client, make_studio_user, studio_status
    ):
        user = make_studio_user(status=studio_status)
        api_client.force_authenticate(user)
        response = api_client.post(reverse(URL), payload(), format="json")
        assert response.status_code == status.HTTP_201_CREATED


@pytest.mark.django_db
class TestUploadedMovie:
    def test_is_a_draft_owned_by_the_callers_studio(
        self, api_client, make_studio_user
    ):
        user = make_studio_user()
        api_client.force_authenticate(user)
        response = api_client.post(reverse(URL), payload(), format="json")
        data = response.json()
        assert data["status"] == "DRAFT"
        assert data["studio"] == user.studio_id
        movie = Movie.objects.get(pk=data["id"])
        assert movie.studio == user.studio
        assert movie.status == Movie.Status.DRAFT
        assert movie.release_date == datetime.date(2026, 3, 1)

    def test_client_cannot_set_status_studio_or_is_active(
        self, api_client, make_studio_user
    ):
        mine = make_studio_user("mine")
        other = make_studio_user("other")
        api_client.force_authenticate(mine)
        response = api_client.post(
            reverse(URL),
            payload(
                status="PUBLISHED", studio=other.studio_id, is_active=False
            ),
            format="json",
        )
        movie = Movie.objects.get(pk=response.json()["id"])
        assert movie.status == Movie.Status.DRAFT
        assert movie.studio == mine.studio
        assert movie.is_active is True

    @pytest.mark.parametrize(
        "bad",
        [
            {"title": ""},
            {"duration_minutes": 0},
            {"release_date": "not-a-date"},
            {"certificate": "XX"},
        ],
    )
    def test_invalid_body_returns_400(self, api_client, make_studio_user, bad):
        api_client.force_authenticate(make_studio_user())
        response = api_client.post(reverse(URL), payload(**bad), format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert Movie.objects.count() == 0

    def test_draft_is_hidden_from_the_public_list_until_published(
        self, api_client, make_studio_user
    ):
        api_client.force_authenticate(make_studio_user())
        created = api_client.post(
            reverse(URL), payload(), format="json"
        ).json()
        api_client.force_authenticate(None)

        assert api_client.get(reverse(URL)).json()["count"] == 0

        Movie.objects.filter(pk=created["id"]).update(
            status=Movie.Status.PUBLISHED
        )
        listing = api_client.get(reverse(URL)).json()
        assert [m["title"] for m in listing["results"]] == ["Moonlight Run"]
