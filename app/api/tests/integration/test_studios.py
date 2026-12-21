import pytest
from django.urls import reverse

from api.models import Studio, User

LIST_URL = "studio-list"
BODY = {
    "name": "Moonlight Films",
    "legal_name": "Moonlight Films Pvt Ltd",
    "contact_email": "hello@moonlight.example",
    "registration_number": "U12345",
}


class FakeAdapter:
    """Stands in for KafkaProducerAdapter: records studio ids, never connects."""

    pushed = []

    def push(self, payload):
        FakeAdapter.pushed.append(payload.studio_id)


@pytest.fixture(autouse=True)
def fake_kafka(monkeypatch):
    FakeAdapter.pushed = []
    monkeypatch.setattr(
        "api.serializers.studio.KafkaProducerAdapter", FakeAdapter
    )
    return FakeAdapter


@pytest.fixture
def admin(db):
    return User.objects.create_superuser("root", "r@example.com", "pw-12345-x")


@pytest.fixture
def customer(db):
    return User.objects.create_user("cust", "c@example.com", "pw-12345-x")


def detail(studio):
    return reverse("studio-detail", args=[studio.pk])


@pytest.mark.django_db
class TestList:
    def test_anonymous_is_rejected(self, api_client):
        r = api_client.get(reverse(LIST_URL))
        assert r.status_code in (401, 403)

    def test_customer_is_forbidden(self, api_client, customer):
        api_client.force_authenticate(customer)
        assert api_client.get(reverse(LIST_URL)).status_code == 403

    def test_admin_sees_every_studio_paginated(
        self, api_client, admin, make_studio_user
    ):
        make_studio_user("a")
        make_studio_user("b")
        api_client.force_authenticate(admin)
        r = api_client.get(reverse(LIST_URL))
        assert r.status_code == 200
        assert r.data["count"] == 2
        assert {s["name"] for s in r.data["results"]} == {
            "a pictures",
            "b pictures",
        }

    def test_studio_account_sees_only_its_own(
        self, api_client, make_studio_user
    ):
        mine = make_studio_user("mine")
        make_studio_user("other")
        api_client.force_authenticate(mine)
        r = api_client.get(reverse(LIST_URL))
        assert r.data["count"] == 1
        assert r.data["results"][0]["id"] == mine.studio_id


@pytest.mark.django_db
class TestCreate:
    def test_admin_creates_a_pending_studio(self, api_client, admin):
        api_client.force_authenticate(admin)
        r = api_client.post(reverse(LIST_URL), BODY, format="json")
        assert r.status_code == 201
        assert r.data["status"] == "PENDING"
        assert Studio.objects.get(pk=r.data["id"]).name == BODY["name"]

    def test_admin_can_set_the_status(self, api_client, admin):
        api_client.force_authenticate(admin)
        r = api_client.post(
            reverse(LIST_URL), {**BODY, "status": "VERIFIED"}, format="json"
        )
        assert r.status_code == 201
        assert r.data["status"] == "VERIFIED"

    def test_studio_account_cannot_create(self, api_client, make_studio_user):
        api_client.force_authenticate(make_studio_user())
        r = api_client.post(reverse(LIST_URL), BODY, format="json")
        assert r.status_code == 403

    def test_customer_cannot_create(self, api_client, customer):
        api_client.force_authenticate(customer)
        r = api_client.post(reverse(LIST_URL), BODY, format="json")
        assert r.status_code == 403

    @pytest.mark.parametrize(
        "bad",
        [{"name": ""}, {"contact_email": "not-an-email"}, {"status": "NOPE"}],
    )
    def test_bad_body_is_rejected(self, api_client, admin, bad):
        api_client.force_authenticate(admin)
        r = api_client.post(reverse(LIST_URL), {**BODY, **bad}, format="json")
        assert r.status_code == 400


@pytest.mark.django_db
class TestRetrieve:
    def test_admin_can_read_any_studio(
        self, api_client, admin, make_studio_user
    ):
        studio = make_studio_user("a").studio
        api_client.force_authenticate(admin)
        assert api_client.get(detail(studio)).status_code == 200

    def test_studio_account_can_read_its_own(
        self, api_client, make_studio_user
    ):
        user = make_studio_user("a")
        api_client.force_authenticate(user)
        r = api_client.get(detail(user.studio))
        assert r.status_code == 200
        assert r.data["name"] == "a pictures"

    def test_studio_account_cannot_see_another_studio(
        self, api_client, make_studio_user
    ):
        me = make_studio_user("me")
        other = make_studio_user("other")
        api_client.force_authenticate(me)
        assert api_client.get(detail(other.studio)).status_code == 404

    def test_customer_is_forbidden(
        self, api_client, customer, make_studio_user
    ):
        studio = make_studio_user("a").studio
        api_client.force_authenticate(customer)
        assert api_client.get(detail(studio)).status_code == 403


@pytest.mark.django_db
class TestUpdate:
    def test_studio_account_updates_its_own_details(
        self, api_client, make_studio_user
    ):
        user = make_studio_user("a")
        api_client.force_authenticate(user)
        r = api_client.put(detail(user.studio), BODY, format="json")
        assert r.status_code == 200
        user.studio.refresh_from_db()
        assert user.studio.name == "Moonlight Films"
        assert user.studio.registration_number == "U12345"

    def test_studio_account_cannot_verify_itself(
        self, api_client, make_studio_user
    ):
        user = make_studio_user("a")
        api_client.force_authenticate(user)
        r = api_client.put(
            detail(user.studio), {**BODY, "status": "VERIFIED"}, format="json"
        )
        assert r.status_code == 200
        user.studio.refresh_from_db()
        assert user.studio.status == Studio.Status.PENDING

    def test_admin_can_change_the_status(
        self, api_client, admin, make_studio_user
    ):
        studio = make_studio_user("a").studio
        api_client.force_authenticate(admin)
        r = api_client.put(
            detail(studio), {**BODY, "status": "VERIFIED"}, format="json"
        )
        assert r.status_code == 200
        studio.refresh_from_db()
        assert studio.status == Studio.Status.VERIFIED

    def test_suspended_studio_cannot_update(
        self, api_client, make_studio_user
    ):
        user = make_studio_user("a", status=Studio.Status.SUSPENDED)
        api_client.force_authenticate(user)
        assert (
            api_client.put(
                detail(user.studio), BODY, format="json"
            ).status_code
            == 403
        )

    def test_studio_account_cannot_update_another_studio(
        self, api_client, make_studio_user
    ):
        me = make_studio_user("me")
        other = make_studio_user("other")
        api_client.force_authenticate(me)
        r = api_client.put(detail(other.studio), BODY, format="json")
        assert r.status_code == 404
        other.studio.refresh_from_db()
        assert other.studio.name == "other pictures"

    def test_put_requires_the_required_fields(
        self, api_client, make_studio_user
    ):
        user = make_studio_user("a")
        api_client.force_authenticate(user)
        r = api_client.put(detail(user.studio), {"name": "X"}, format="json")
        assert r.status_code == 400

    @pytest.mark.parametrize("method", ["patch", "delete", "post"])
    def test_other_methods_are_not_allowed(
        self, api_client, admin, make_studio_user, method
    ):
        studio = make_studio_user("a").studio
        api_client.force_authenticate(admin)
        r = getattr(api_client, method)(detail(studio), BODY, format="json")
        assert r.status_code == 405


@pytest.mark.django_db
class TestKafkaMessageOnUpdate:
    """Every update saved through the serializer sends one message."""

    def put(self, client, studio, status):
        return client.put(
            detail(studio), {**BODY, "status": status}, format="json"
        )

    def test_an_admin_update_sends_one_message(
        self,
        api_client,
        admin,
        make_studio_user,
        fake_kafka,
        django_capture_on_commit_callbacks,
    ):
        studio = make_studio_user("a").studio
        api_client.force_authenticate(admin)
        with django_capture_on_commit_callbacks(execute=True):
            assert self.put(api_client, studio, "VERIFIED").status_code == 200
        assert fake_kafka.pushed == [str(studio.pk)]

    def test_every_update_sends_a_message_whatever_the_status(
        self,
        api_client,
        admin,
        make_studio_user,
        fake_kafka,
        django_capture_on_commit_callbacks,
    ):
        studio = make_studio_user("a", status=Studio.Status.VERIFIED).studio
        api_client.force_authenticate(admin)
        with django_capture_on_commit_callbacks(execute=True):
            self.put(api_client, studio, "VERIFIED")  # nothing changed
            self.put(api_client, studio, "SUSPENDED")
        assert fake_kafka.pushed == [str(studio.pk)] * 2

    def test_a_studio_account_editing_its_own_details_sends_one(
        self,
        api_client,
        make_studio_user,
        fake_kafka,
        django_capture_on_commit_callbacks,
    ):
        user = make_studio_user("a")
        api_client.force_authenticate(user)
        with django_capture_on_commit_callbacks(execute=True):
            api_client.put(detail(user.studio), BODY, format="json")
        assert fake_kafka.pushed == [str(user.studio_id)]

    def test_no_message_before_the_commit(
        self,
        api_client,
        admin,
        make_studio_user,
        fake_kafka,
        django_capture_on_commit_callbacks,
    ):
        studio = make_studio_user("a").studio
        api_client.force_authenticate(admin)
        with django_capture_on_commit_callbacks(execute=False):
            self.put(api_client, studio, "VERIFIED")
        assert fake_kafka.pushed == []  # saved, but not committed yet

    def test_rejected_or_invalid_requests_send_nothing(
        self,
        api_client,
        admin,
        customer,
        make_studio_user,
        fake_kafka,
        django_capture_on_commit_callbacks,
    ):
        studio = make_studio_user("a").studio
        with django_capture_on_commit_callbacks(execute=True):
            api_client.force_authenticate(customer)
            assert (
                api_client.put(detail(studio), BODY, "json").status_code == 403
            )
            api_client.force_authenticate(admin)
            bad = api_client.put(detail(studio), {"name": ""}, format="json")
            assert bad.status_code == 400
            assert api_client.get(detail(studio)).status_code == 200
        assert fake_kafka.pushed == []

    def test_creating_a_studio_sends_nothing(
        self,
        api_client,
        admin,
        fake_kafka,
        django_capture_on_commit_callbacks,
    ):
        api_client.force_authenticate(admin)
        with django_capture_on_commit_callbacks(execute=True):
            r = api_client.post(reverse(LIST_URL), BODY, format="json")
        assert r.status_code == 201
        assert fake_kafka.pushed == []
