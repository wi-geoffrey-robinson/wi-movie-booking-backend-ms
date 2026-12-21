import pytest
from django.urls import reverse
from rest_framework import status

from api.models import Studio, User

from .conftest import PASSWORD

URL_NAME = "register-studio"


def body(**overrides):
    data = {
        "username": "acme",
        "email": "acme@example.com",
        "password": PASSWORD,
        "studio_name": "Acme Pictures",
        "legal_name": "Acme Pictures Pvt Ltd",
        "registration_number": "U12345",
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
class TestRegisterStudio:
    def test_creates_studio_user_and_pending_studio_together(self, api_client):
        response = api_client.post(reverse(URL_NAME), body(), format="json")
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert "password" not in data
        assert data["studio"]["status"] == "PENDING"

        user = User.objects.get(username="acme")
        assert user.role == User.Role.STUDIO
        assert user.check_password(PASSWORD)
        assert user.studio.name == "Acme Pictures"
        assert user.studio.status == Studio.Status.PENDING
        assert user.studio.contact_email == "acme@example.com"
        assert (user.is_staff, user.is_superuser) == (False, False)

    def test_studio_name_is_required(self, api_client):
        data = body()
        del data["studio_name"]
        response = api_client.post(reverse(URL_NAME), data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert Studio.objects.count() == 0

    def test_weak_password_is_rejected_and_nothing_is_created(
        self, api_client
    ):
        response = api_client.post(
            reverse(URL_NAME), body(password="123"), format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert (User.objects.count(), Studio.objects.count()) == (0, 0)

    def test_duplicate_username_leaves_no_orphan_studio(self, api_client):
        api_client.post(reverse(URL_NAME), body(), format="json")
        response = api_client.post(
            reverse(URL_NAME),
            body(email="other@example.com", studio_name="Second"),
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert Studio.objects.count() == 1

    def test_cannot_pick_role_or_status(self, api_client):
        api_client.post(
            reverse(URL_NAME),
            body(role="ADMIN", status="VERIFIED", is_staff=True),
            format="json",
        )
        user = User.objects.get(username="acme")
        assert user.role == User.Role.STUDIO
        assert user.studio.status == Studio.Status.PENDING
        assert user.is_staff is False
