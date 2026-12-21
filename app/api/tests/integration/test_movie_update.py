import datetime

import pytest

from api.models import Movie, Studio
from api.serializers import MovieUpdateSerializer
from api.serializers import movie_update as module


class FakeAdapter:
    pushed = []

    def __init__(self, payload):
        self.payload = payload

    def push(self):
        FakeAdapter.pushed.append(self.payload)


@pytest.fixture(autouse=True)
def fake_adapter(monkeypatch):
    FakeAdapter.pushed = []
    monkeypatch.setattr(module, "MovieUpdatedAdapter", FakeAdapter)
    # Saving a movie clears the list cache; keep these tests off Redis.
    monkeypatch.setattr("api.signals._invalidate_movie_pages", lambda: None)
    return FakeAdapter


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


def save(movie, data, capture, execute=True):
    serializer = MovieUpdateSerializer(movie, data=data, partial=True)
    serializer.is_valid(raise_exception=True)
    with capture(execute=execute) as callbacks:
        saved = serializer.save()
    return saved, callbacks


@pytest.mark.django_db
class TestMovieUpdateSerializer:
    def test_saves_the_change_and_publishes_one_event(
        self, movie, fake_adapter, django_capture_on_commit_callbacks
    ):
        save(movie, {"title": "New title"}, django_capture_on_commit_callbacks)

        movie.refresh_from_db()
        assert movie.title == "New title"
        (payload,) = fake_adapter.pushed
        assert payload.movie_id == movie.id
        assert payload.studio_id == movie.studio_id
        assert payload.status == "DRAFT"
        assert payload.changed_fields == ["title"]
        assert payload.updated_at == movie.updated_at.isoformat()

    def test_lists_every_changed_field_sorted(
        self, movie, fake_adapter, django_capture_on_commit_callbacks
    ):
        save(
            movie,
            {"language": "Tamil", "duration_minutes": 90, "title": "T"},
            django_capture_on_commit_callbacks,
        )
        assert fake_adapter.pushed[0].changed_fields == [
            "duration_minutes",
            "language",
            "title",
        ]

    def test_unchanged_values_publish_nothing(
        self, movie, fake_adapter, django_capture_on_commit_callbacks
    ):
        save(movie, {"title": "Old title"}, django_capture_on_commit_callbacks)
        assert fake_adapter.pushed == []

    def test_event_waits_for_the_commit(
        self, movie, fake_adapter, django_capture_on_commit_callbacks
    ):
        _, callbacks = save(
            movie,
            {"title": "X"},
            django_capture_on_commit_callbacks,
            execute=False,
        )
        assert fake_adapter.pushed == []  # saved, but not yet committed
        # (the cache-clearing signal also registers an on-commit callback)
        pushes = [
            c
            for c in callbacks
            if getattr(c, "__func__", None) is FakeAdapter.push
        ]
        assert len(pushes) == 1
        pushes[0]()  # the commit happens
        assert len(fake_adapter.pushed) == 1

    def test_status_studio_and_id_cannot_be_changed(
        self, movie, fake_adapter, django_capture_on_commit_callbacks
    ):
        other = Studio.objects.create(name="O", contact_email="o@example.com")
        save(
            movie,
            {
                "status": "PUBLISHED",
                "studio": other.id,
                "id": 999,
                "title": "X",
            },
            django_capture_on_commit_callbacks,
        )
        movie.refresh_from_db()
        assert movie.status == Movie.Status.DRAFT
        assert movie.studio_id != other.id
        assert movie.id != 999
        assert fake_adapter.pushed[0].changed_fields == ["title"]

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
