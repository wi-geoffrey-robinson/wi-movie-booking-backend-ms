from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user. Extends AbstractUser so passwords are hashed and Django auth works."""

    email = models.EmailField(unique=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.username


class Movie(models.Model):
    class Certificate(models.TextChoices):
        U = "U", "U"
        UA = "UA", "UA"
        A = "A", "A"

    title = models.CharField(max_length=255)
    description = models.TextField()
    release_date = models.DateField()
    duration_minutes = models.PositiveIntegerField()
    language = models.CharField(max_length=50)
    genre = models.CharField(max_length=100, blank=True)
    certificate = models.CharField(
        max_length=2, choices=Certificate.choices, blank=True
    )
    poster_url = models.URLField(max_length=500, blank=True)
    is_active = models.BooleanField(default=True)
    actors = models.ManyToManyField(
        "Actor", through="MovieActor", related_name="movies"
    )
    directors = models.ManyToManyField(
        "Director", through="MovieDirector", related_name="movies"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class Actor(models.Model):
    name = models.CharField(max_length=255)
    birth_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Director(models.Model):
    name = models.CharField(max_length=255)
    birth_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class MovieActor(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    actor = models.ForeignKey(Actor, on_delete=models.CASCADE)
    character_name = models.CharField(max_length=255, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["movie", "actor"], name="uniq_movie_actor"
            ),
        ]

    def __str__(self):
        return f"{self.actor} in {self.movie}"


class MovieDirector(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    director = models.ForeignKey(Director, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["movie", "director"], name="uniq_movie_director"
            ),
        ]

    def __str__(self):
        return f"{self.director} directed {self.movie}"


class Theatre(models.Model):
    name = models.CharField(max_length=255)
    city = models.CharField(max_length=100, db_index=True)
    address = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.city})"


class Screen(models.Model):
    theatre = models.ForeignKey(
        Theatre, on_delete=models.CASCADE, related_name="screens"
    )
    name = models.CharField(max_length=100)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["theatre", "name"], name="uniq_screen_per_theatre"
            ),
        ]

    def __str__(self):
        return f"{self.theatre.name} - {self.name}"


class Seat(models.Model):
    class SeatType(models.TextChoices):
        REGULAR = "REGULAR", "Regular"
        PREMIUM = "PREMIUM", "Premium"

    screen = models.ForeignKey(
        Screen, on_delete=models.CASCADE, related_name="seats"
    )
    row = models.CharField(max_length=3)
    number = models.PositiveSmallIntegerField()
    seat_type = models.CharField(
        max_length=10, choices=SeatType.choices, default=SeatType.REGULAR
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["screen", "row", "number"], name="uniq_seat_per_screen"
            ),
        ]

    def __str__(self):
        return f"{self.row}{self.number}"


class Show(models.Model):
    movie = models.ForeignKey(
        Movie, on_delete=models.CASCADE, related_name="shows"
    )
    screen = models.ForeignKey(
        Screen, on_delete=models.CASCADE, related_name="shows"
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    base_price = models.DecimalField(max_digits=8, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["movie", "start_time"], name="show_movie_start_idx"
            ),
            models.Index(
                fields=["screen", "start_time"], name="show_screen_start_idx"
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["screen", "start_time"], name="uniq_show_screen_start"
            ),
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="show_end_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.movie} @ {self.start_time:%Y-%m-%d %H:%M}"


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        CONFIRMED = "CONFIRMED", "Confirmed"
        CANCELLED = "CANCELLED", "Cancelled"
        EXPIRED = "EXPIRED", "Expired"

    user = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="bookings"
    )
    show = models.ForeignKey(
        Show, on_delete=models.PROTECT, related_name="bookings"
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["user", "-created_at"], name="booking_user_created_idx"
            ),
            models.Index(
                fields=["status", "created_at"],
                name="booking_status_created_idx",
            ),
        ]

    def __str__(self):
        return f"Booking {self.pk} ({self.status})"


class BookingSeat(models.Model):
    booking = models.ForeignKey(
        Booking, on_delete=models.CASCADE, related_name="booking_seats"
    )
    # show is denormalised from booking so the DB can enforce one sale per seat.
    show = models.ForeignKey(
        Show, on_delete=models.PROTECT, related_name="booking_seats"
    )
    seat = models.ForeignKey(
        Seat, on_delete=models.PROTECT, related_name="booking_seats"
    )
    price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["show", "seat"], name="uniq_seat_per_show"
            ),
        ]

    def __str__(self):
        return f"{self.seat} for show {self.show_id}"


class Payment(models.Model):
    class Status(models.TextChoices):
        INITIATED = "INITIATED", "Initiated"
        SUCCEEDED = "SUCCEEDED", "Succeeded"
        FAILED = "FAILED", "Failed"
        REFUNDED = "REFUNDED", "Refunded"

    booking = models.ForeignKey(
        Booking, on_delete=models.PROTECT, related_name="payments"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.INITIATED
    )
    provider_ref = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payment {self.pk} ({self.status})"
