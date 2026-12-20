import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.models import User

PASSWORD = "a-Str0ng-passw0rd"


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="geoff", email="geoff@example.com", password=PASSWORD
    )


@pytest.mark.django_db
class TestRegister:
    def test_register_creates_user_with_hashed_password(self, api_client):
        response = api_client.post(
            reverse("register"),
            {
                "username": "new",
                "email": "new@example.com",
                "password": PASSWORD,
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert "password" not in response.json()
        created = User.objects.get(username="new")
        assert created.password != PASSWORD
        assert created.check_password(PASSWORD)

    def test_register_rejects_weak_password(self, api_client):
        response = api_client.post(
            reverse("register"),
            {"username": "new", "email": "new@example.com", "password": "123"},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_rejects_duplicate_email(self, api_client, user):
        response = api_client.post(
            reverse("register"),
            {"username": "other", "email": user.email, "password": PASSWORD},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestLoginLogout:
    def test_login_success_sets_session(self, api_client, user):
        response = api_client.post(
            reverse("login"),
            {"username": "geoff", "password": PASSWORD},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["username"] == "geoff"
        assert "sessionid" in response.cookies
        assert "csrftoken" in response.cookies

    def test_login_wrong_password_returns_401(self, api_client, user):
        response = api_client.post(
            reverse("login"),
            {"username": "geoff", "password": "wrong"},
            format="json",
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_logout_ends_session(self, api_client, user):
        api_client.force_authenticate(user=user)
        response = api_client.post(reverse("logout"))
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_logout_requires_authentication(self, api_client):
        response = api_client.post(reverse("logout"))
        assert response.status_code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        )
