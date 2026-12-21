import pytest
from django.core.management import call_command

from api.models import Movie, Studio, User


@pytest.mark.django_db
class TestSeedStudio:
    def test_creates_a_pending_studio_account_and_20_draft_movies(self):
        call_command("seed_studio")

        studio = Studio.objects.get(name="Moonlight Pictures")
        assert studio.status == Studio.Status.PENDING
        user = User.objects.get(username="moonlight")
        assert user.role == User.Role.STUDIO
        assert user.studio == studio
        assert user.check_password("moonlight-pass-123")
        assert not user.is_staff

        movies = Movie.objects.filter(studio=studio)
        assert movies.count() == 20
        assert set(movies.values_list("status", flat=True)) == {"DRAFT"}
        assert not movies.filter(language="").exists()
        assert not Movie.objects.filter(
            status=Movie.Status.PUBLISHED, studio=studio
        ).exists()

    def test_is_idempotent(self):
        call_command("seed_studio")
        counts = (
            Studio.objects.count(),
            User.objects.count(),
            Movie.objects.count(),
        )
        call_command("seed_studio")
        assert counts == (
            Studio.objects.count(),
            User.objects.count(),
            Movie.objects.count(),
        )

    def test_rerun_does_not_undo_verification_or_reset_the_password(self):
        call_command("seed_studio")
        Studio.objects.filter(name="Moonlight Pictures").update(
            status=Studio.Status.VERIFIED
        )
        user = User.objects.get(username="moonlight")
        user.set_password("changed-password-9")
        user.save()

        call_command("seed_studio")

        assert (
            Studio.objects.get(name="Moonlight Pictures").status
            == Studio.Status.VERIFIED
        )
        assert User.objects.get(username="moonlight").check_password(
            "changed-password-9"
        )

    def test_fills_in_only_the_missing_movies(self):
        call_command("seed_studio")
        Movie.objects.filter(title="Orbit Nine").delete()
        call_command("seed_studio")
        assert (
            Movie.objects.filter(studio__name="Moonlight Pictures").count()
            == 20
        )

    def test_does_not_touch_the_public_seed_movies(self):
        call_command("seed_movies")
        before = Movie.objects.filter(studio__isnull=True).count()
        call_command("seed_studio")
        assert Movie.objects.filter(studio__isnull=True).count() == before
