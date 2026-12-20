from rest_framework import serializers

from api.models import BookingSeat


class BookingSeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingSeat
        fields = "__all__"
        read_only_fields = ["price"]
