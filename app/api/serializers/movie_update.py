from django.db import transaction
from rest_framework import serializers

from api.kafka_producer import MovieUpdated, MovieUpdatedAdapter
from api.models import Movie


class MovieUpdateSerializer(serializers.ModelSerializer):
    """
    Body of PATCH /movies/<id>/. Studios can edit a movie's details but not its
    status or owner. A `movie_updated` Kafka event is published once the change
    is committed, and only when something actually changed.
    """

    class Meta:
        model = Movie
        fields = [
            "id",
            "title",
            "description",
            "release_date",
            "duration_minutes",
            "language",
            "genre",
            "certificate",
            "poster_url",
            "status",
            "studio",
            "updated_at",
        ]
        read_only_fields = ["id", "status", "studio", "updated_at"]
        extra_kwargs = {"duration_minutes": {"min_value": 1}}

    def update(self, instance, validated_data):
        changed_fields = sorted(
            field
            for field, value in validated_data.items()
            if getattr(instance, field) != value
        )
        instance = super().update(instance, validated_data)

        if changed_fields:
            payload = MovieUpdated(
                movie_id=instance.pk,
                studio_id=instance.studio_id,
                status=instance.status,
                changed_fields=changed_fields,
                updated_at=instance.updated_at.isoformat(),
            )
            # After commit: never announce a change that was rolled back.
            transaction.on_commit(MovieUpdatedAdapter(payload).push)
        return instance
