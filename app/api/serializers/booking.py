from rest_framework import serializers

from api.models import Booking


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = "__all__"
        # Set by the booking service, never by the client.
        read_only_fields = [
            "user",
            "status",
            "total_amount",
            "created_at",
            "updated_at",
        ]
