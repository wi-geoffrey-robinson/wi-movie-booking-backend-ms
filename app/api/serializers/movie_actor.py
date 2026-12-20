from rest_framework import serializers

from api.models import MovieActor


class MovieActorSerializer(serializers.ModelSerializer):
    class Meta:
        model = MovieActor
        fields = "__all__"
