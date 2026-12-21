import pytest
from django.db import IntegrityError, transaction
from django.test import Client
from django.urls import reverse
from rest_framework import status

from api.models import Studio, User

from .conftest import PASSWORD


@pytest.mark.django_db
class TestRoleMapsToAdminFlags:
    def test_new_users_are_customers_without_admin_flags(self):
        user = User.objects.create_user("c1", "c1@example.com", PASSWORD)
        assert user.role == User.Role.CUSTOMER
        assert (user.is_staff, user.is_superuser) == (False, False)

    def test_admin_role_makes_staff_and_superuser(self):
        user = User.objects.create_user(
            "a1", "a1@example.com", PASSWORD, role=User.Role.ADMIN
        )
        assert (user.is_staff, user.is_superuser) == (True, True)

    def test_flags_cannot_be_set_without_the_role(self):
        user = User.objects.create_user(
            "c2", "c2@example.com", PASSWORD, is_staff=True, is_superuser=True
        )
        user.refresh_from_db()
        assert (user.is_staff, user.is_superuser) == (False, False)

    def test_demoting_an_admin_removes_admin_access(self):
        user = User.objects.create_user(
            "a2", "a2@example.com", PASSWORD, role=User.Role.ADMIN
        )
        user.role = User.Role.CUSTOMER
        user.save(update_fields=["role"])
        user.refresh_from_db()
        assert (user.is_staff, user.is_superuser) == (False, False)

    def test_create_superuser_gets_admin_role(self):
        user = User.objects.create_superuser(
            "root", "root@example.com", PASSWORD
        )
        assert user.role == User.Role.ADMIN
        assert (user.is_staff, user.is_superuser) == (True, True)

    def test_queryset_update_cannot_make_a_customer_staff(self):
        user = User.objects.create_user("c3", "c3@example.com", PASSWORD)
        with pytest.raises(IntegrityError), transaction.atomic():
            User.objects.filter(pk=user.pk).update(is_staff=True)


@pytest.mark.django_db
class TestStudioConstraint:
    def test_studio_role_requires_a_studio(self):
        with pytest.raises(IntegrityError), transaction.atomic():
            User.objects.create_user(
                "s0", "s0@example.com", PASSWORD, role=User.Role.STUDIO
            )

    def test_customer_cannot_have_a_studio(self):
        studio = Studio.objects.create(name="S", contact_email="s@example.com")
        with pytest.raises(IntegrityError), transaction.atomic():
            User.objects.create_user(
                "c4", "c4@example.com", PASSWORD, studio=studio
            )


@pytest.mark.django_db
class TestDjangoAdminAccess:
    def test_admin_role_can_open_the_admin(self):
        admin = User.objects.create_user(
            "a3", "a3@example.com", PASSWORD, role=User.Role.ADMIN
        )
        client = Client()
        client.force_login(admin)
        assert client.get(reverse("admin:index")).status_code == 200

    def test_studio_and_customer_roles_cannot(self, make_studio_user):
        customer = User.objects.create_user("c5", "c5@example.com", PASSWORD)
        for user in (make_studio_user("s1"), customer):
            client = Client()
            client.force_login(user)
            response = client.get(reverse("admin:index"))
            assert response.status_code == 302
            assert reverse("admin:login") in response["Location"]

    def test_admin_can_add_a_user_with_a_role_from_the_admin_form(self):
        admin = User.objects.create_user(
            "a4", "a4@example.com", PASSWORD, role=User.Role.ADMIN
        )
        client = Client()
        client.force_login(admin)
        response = client.post(
            reverse("admin:api_user_add"),
            {
                "username": "made-in-admin",
                "email": "m@example.com",
                "usable_password": "true",
                "password1": PASSWORD,
                "password2": PASSWORD,
                "role": User.Role.CUSTOMER,
            },
        )
        assert response.status_code == 302, response.content[:500]
        assert (
            User.objects.get(username="made-in-admin").role
            == User.Role.CUSTOMER
        )

    def test_admin_form_rejects_studio_role_without_a_studio(self):
        admin = User.objects.create_user(
            "a5", "a5@example.com", PASSWORD, role=User.Role.ADMIN
        )
        client = Client()
        client.force_login(admin)
        response = client.post(
            reverse("admin:api_user_add"),
            {
                "username": "no-studio",
                "email": "n@example.com",
                "usable_password": "true",
                "password1": PASSWORD,
                "password2": PASSWORD,
                "role": User.Role.STUDIO,
            },
        )
        assert response.status_code == 200  # form re-rendered with an error
        assert not User.objects.filter(username="no-studio").exists()


@pytest.mark.django_db
class TestPublicRegistrationCannotElevate:
    def test_register_ignores_role_and_staff_flags(self, api_client):
        response = api_client.post(
            reverse("register"),
            {
                "username": "sneaky",
                "email": "sneaky@example.com",
                "password": PASSWORD,
                "role": "ADMIN",
                "is_staff": True,
                "is_superuser": True,
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        user = User.objects.get(username="sneaky")
        assert user.role == User.Role.CUSTOMER
        assert (user.is_staff, user.is_superuser) == (False, False)
