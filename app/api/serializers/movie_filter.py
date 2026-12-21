from rest_framework import serializers


class MovieFilterSerializer(serializers.Serializer):
    """Validates the query parameters accepted by the movie list endpoint."""

    ORDERINGS = ("release_date", "-release_date", "title", "-title")

    actor = serializers.IntegerField(required=False, min_value=1)
    director = serializers.IntegerField(required=False, min_value=1)
    genre = serializers.CharField(required=False, max_length=100)
    language = serializers.CharField(required=False, max_length=50)
    ordering = serializers.ChoiceField(choices=ORDERINGS, required=False)
