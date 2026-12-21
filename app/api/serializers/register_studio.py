from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from api.models import Studio, User


class RegisterStudioSerializer(serializers.ModelSerializer):
    """Create a studio account: a STUDIO user plus a PENDING Studio, together."""

    password = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )
    studio_name = serializers.CharField(write_only=True, max_length=255)
    legal_name = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=255
    )
    registration_number = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=100
    )
    studio = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "password",
            "studio_name",
            "legal_name",
            "registration_number",
            "studio",
        ]
        read_only_fields = ["id"]

    def get_studio(self, user):
        return {
            "id": user.studio_id,
            "name": user.studio.name,
            "status": user.studio.status,
        }

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        # One transaction: a failure creating the user leaves no orphan studio.
        studio = Studio.objects.create(
            name=validated_data.pop("studio_name"),
            legal_name=validated_data.pop("legal_name", ""),
            registration_number=validated_data.pop("registration_number", ""),
            contact_email=validated_data["email"],
        )
        return User.objects.create_user(
            role=User.Role.STUDIO, studio=studio, **validated_data
        )
