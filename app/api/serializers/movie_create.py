from rest_framework import serializers

from api.models import Movie


class MovieCreateSerializer(serializers.ModelSerializer):
    """
    Body of POST /movies/. The studio and status are never taken from the
    client: the movie belongs to the caller's studio and starts as a DRAFT.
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
        ]
        read_only_fields = ["id", "status", "studio"]
        extra_kwargs = {"duration_minutes": {"min_value": 1}}

    def create(self, validated_data):
        return Movie.objects.create(
            studio=self.context["request"].user.studio,
            status=Movie.Status.DRAFT,
            **validated_data,
        )
