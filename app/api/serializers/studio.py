from django.db import transaction
from rest_framework import serializers

from api.kafka_producer import KafkaProducerAdapter, StudioVerified
from api.models import Studio, User


class StudioSerializer(serializers.ModelSerializer):
    """
    A studio as seen through /studios/. Only an admin account can set `status`
    (that is how a studio is verified or suspended). For everyone else it is
    read-only, so a studio cannot verify itself.

    Every update saved through this serializer publishes a Kafka message.
    """

    class Meta:
        model = Studio
        fields = [
            "id",
            "name",
            "legal_name",
            "contact_email",
            "registration_number",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not (
            user and user.is_authenticated and user.role == User.Role.ADMIN
        ):
            self.fields["status"].read_only = True

    def update(self, instance, validated_data):
        studio = super().update(instance, validated_data)
        # After the commit, so a rolled-back save never sends a message.
        transaction.on_commit(
            lambda: KafkaProducerAdapter().push(
                StudioVerified(studio_id=str(studio.pk))
            )
        )
        return studio
