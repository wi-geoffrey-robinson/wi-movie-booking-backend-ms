import pytest
from django.urls import reverse

from api.models import Studio, User


class FakeAdapter:
    """Stands in for KafkaProducerAdapter: records studio ids, never connects."""

    pushed = []

    def push(self, payload):
        FakeAdapter.pushed.append(payload.studio_id)


@pytest.fixture(autouse=True)
def fake_kafka(monkeypatch):
    FakeAdapter.pushed = []
    monkeypatch.setattr("api.signals.KafkaProducerAdapter", FakeAdapter)
    return FakeAdapter


@pytest.fixture
def admin_client(client, db):
    admin = User.objects.create_superuser(
        "root", "r@example.com", "pw-12345-x"
    )
    client.force_login(admin)
    return client


def make_studio(name="s", status=Studio.Status.PENDING):
    return Studio.objects.create(
        name=name, contact_email=f"{name}@example.com", status=status
    )


@pytest.mark.django_db
class TestModelSave:
    def test_updating_a_studio_sends_one_message(
        self, fake_kafka, django_capture_on_commit_callbacks
    ):
        studio = make_studio()
        with django_capture_on_commit_callbacks(execute=True):
            studio.status = Studio.Status.VERIFIED
            studio.save()
        assert fake_kafka.pushed == [str(studio.pk)]

    def test_creating_a_studio_sends_nothing(
        self, fake_kafka, django_capture_on_commit_callbacks
    ):
        with django_capture_on_commit_callbacks(execute=True):
            make_studio()
        assert fake_kafka.pushed == []

    def test_no_message_before_the_commit(
        self, fake_kafka, django_capture_on_commit_callbacks
    ):
        studio = make_studio()
        with django_capture_on_commit_callbacks(execute=False):
            studio.save()
        assert fake_kafka.pushed == []

    def test_queryset_update_sends_nothing(
        self, fake_kafka, django_capture_on_commit_callbacks
    ):
        studio = make_studio()
        with django_capture_on_commit_callbacks(execute=True):
            Studio.objects.filter(pk=studio.pk).update(name="x")
        assert fake_kafka.pushed == []


@pytest.mark.django_db
class TestDjangoAdmin:
    def test_edit_form_sends_one_message(
        self, admin_client, fake_kafka, django_capture_on_commit_callbacks
    ):
        studio = make_studio()
        with django_capture_on_commit_callbacks(execute=True):
            r = admin_client.post(
                reverse("admin:api_studio_change", args=[studio.pk]),
                {
                    "name": studio.name,
                    "legal_name": "",
                    "contact_email": studio.contact_email,
                    "registration_number": "",
                    "status": Studio.Status.VERIFIED,
                },
            )
        assert r.status_code == 302  # saved, redirected to the list
        studio.refresh_from_db()
        assert studio.status == Studio.Status.VERIFIED
        assert fake_kafka.pushed == [str(studio.pk)]

    @pytest.mark.parametrize(
        "action, status",
        [
            ("verify_studios", Studio.Status.VERIFIED),
            ("suspend_studios", Studio.Status.SUSPENDED),
        ],
    )
    def test_bulk_actions_send_one_message_per_studio(
        self,
        admin_client,
        fake_kafka,
        django_capture_on_commit_callbacks,
        action,
        status,
    ):
        a, b = make_studio("a"), make_studio("b")
        with django_capture_on_commit_callbacks(execute=True):
            admin_client.post(
                reverse("admin:api_studio_changelist"),
                {"action": action, "_selected_action": [a.pk, b.pk]},
            )
        a.refresh_from_db()
        b.refresh_from_db()
        assert (a.status, b.status) == (status, status)
        assert sorted(fake_kafka.pushed) == sorted([str(a.pk), str(b.pk)])

    def test_bulk_action_moves_updated_at(
        self, admin_client, django_capture_on_commit_callbacks
    ):
        studio = make_studio()
        before = studio.updated_at
        with django_capture_on_commit_callbacks(execute=True):
            admin_client.post(
                reverse("admin:api_studio_changelist"),
                {"action": "verify_studios", "_selected_action": [studio.pk]},
            )
        studio.refresh_from_db()
        assert studio.updated_at > before
