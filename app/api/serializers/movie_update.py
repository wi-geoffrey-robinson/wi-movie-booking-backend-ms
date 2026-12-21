from rest_framework import serializers

from api.models import Movie


class MovieUpdateSerializer(serializers.ModelSerializer):
    """
    Body of PATCH /movies/<id>/. Studios can edit a movie's details but not its
    status or owner.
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

    # TODO: publish a `movie_updated` Kafka event from here.
    #  Override update(): work out which fields changed (compare validated_data
    #  with the instance before saving), call super().update(), then, only if
    #  something changed, build the payload and call the adapter's push() inside
    #  transaction.on_commit(...) so a rolled-back save never sends an event.
