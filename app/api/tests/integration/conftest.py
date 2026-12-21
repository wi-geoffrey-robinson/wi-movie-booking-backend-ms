import pytest
from rest_framework.test import APIClient

from api.models import Studio, User

PASSWORD = "a-Str0ng-passw0rd"


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_studio_user(db):
    def _make(username="studio1", status=Studio.Status.PENDING):
        studio = Studio.objects.create(
            name=f"{username} pictures",
            contact_email=f"{username}@example.com",
            status=status,
        )
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password=PASSWORD,
            role=User.Role.STUDIO,
            studio=studio,
        )

    return _make
