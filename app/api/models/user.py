from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user. Extends AbstractUser so passwords are hashed and Django auth works."""

    email = models.EmailField(unique=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.username
