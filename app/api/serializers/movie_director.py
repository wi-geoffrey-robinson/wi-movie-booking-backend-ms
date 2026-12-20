from rest_framework import serializers

from api.models import MovieDirector


class MovieDirectorSerializer(serializers.ModelSerializer):
    class Meta:
        model = MovieDirector
        fields = "__all__"
