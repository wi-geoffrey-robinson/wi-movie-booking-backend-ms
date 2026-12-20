from rest_framework import serializers

from api.models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        # Explicit list: "__all__" would expose the password hash and staff flags.
        fields = ["id", "username", "email"]
        read_only_fields = ["id"]
