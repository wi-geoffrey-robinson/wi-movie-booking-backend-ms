from rest_framework import serializers


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = "User"
        fields = "__all__"


class MovieSerializer(serializers.ModelSerializer):
    class Meta:
        model = "Movie"
        fields = "__all__"


class ActorSerializer(serializers.ModelSerializer):
    class Meta:
        model = "Actor"
        fields = "__all__"


class DirectorSerializer(serializers.ModelSerializer):
    class Meta:
        model = "Director"
        fields = "__all__"


class MovieActorSerializer(serializers.ModelSerializer):
    class Meta:
        model = "MovieActor"
        fields = "__all__"


class MovieDirectorSerializer(serializers.ModelSerializer):
    class Meta:
        model = "MovieDirector"
        fields = "__all__"


class TheatreSerializer(serializers.ModelSerializer):
    class Meta:
        model = "Theatre"
        fields = "__all__"


class ScreeningSerializer(serializers.ModelSerializer):
    class Meta:
        model = "Screen"
        fields = "__all__"


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = "Ticket"
        fields = "__all__"


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = "Booking"
        fields = "__all__"


class SeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = "Seat"
        fields = "__all__"


class ShowSerializer(serializers.ModelSerializer):
    class Meta:
        model = "Show"
        fields = "__all__"


class BookingSeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = "BookingSeat"
        fields = "__all__"
