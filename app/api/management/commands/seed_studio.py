import datetime

from django.core.management.base import BaseCommand
from django.db import transaction

from api.models import Movie, Studio, User

STUDIO_NAME = "Moonlight Pictures"
STUDIO_EMAIL = "moonlight@example.com"
USERNAME = "moonlight"
PASSWORD = "moonlight-pass-123"  # local development only

# (title, release date, language, genre, certificate, minutes, description)
MOVIES = [
    (
        "Midnight Express Run",
        (2024, 1, 12),
        "Hindi",
        "Thriller",
        "UA",
        128,
        "A courier races a night train across the country with a package that someone wants badly.",
    ),
    (
        "The Last Lighthouse",
        (2024, 2, 2),
        "English",
        "Drama",
        "U",
        112,
        "A keeper refuses to leave a lighthouse that the coast guard wants to switch off.",
    ),
    (
        "Monsoon Letters",
        (2024, 3, 8),
        "Hindi",
        "Romance",
        "U",
        134,
        "Two strangers fall in love through letters mixed up by a flooded post office.",
    ),
    (
        "Neon Bazaar",
        (2024, 3, 29),
        "Tamil",
        "Sci-Fi",
        "UA",
        141,
        "In a future Chennai, a street vendor finds a market that sells memories.",
    ),
    (
        "Saffron Skies",
        (2024, 4, 19),
        "Hindi",
        "Adventure",
        "U",
        119,
        "Three cousins chase a hot air balloon race across Rajasthan.",
    ),
    (
        "Paper Tigers",
        (2024, 5, 10),
        "English",
        "Comedy",
        "UA",
        104,
        "A failing newspaper hires the wrong intern and accidentally exposes a scandal.",
    ),
    (
        "The Quiet Harvest",
        (2024, 5, 31),
        "Kannada",
        "Drama",
        "U",
        126,
        "A drought tests a village and the farmer who will not sell his land.",
    ),
    (
        "Echoes of Kolkata",
        (2024, 6, 21),
        "Bengali",
        "Mystery",
        "UA",
        137,
        "A retired detective reopens a case that ended with a vanished violin.",
    ),
    (
        "Velvet Hour",
        (2024, 7, 12),
        "English",
        "Drama",
        "A",
        118,
        "A jazz singer gets one last chance at a comeback on a rainy Friday.",
    ),
    (
        "Cricket Season",
        (2024, 8, 2),
        "Hindi",
        "Sports",
        "U",
        143,
        "A small-town team enters the district cup with one real bat and a borrowed ball.",
    ),
    (
        "Ghats at Dawn",
        (2024, 8, 23),
        "Hindi",
        "Drama",
        "U",
        109,
        "A boatman and a photographer share one morning on the river.",
    ),
    (
        "Orbit Nine",
        (2024, 9, 13),
        "English",
        "Sci-Fi",
        "UA",
        152,
        "A crew on a failing station has nine orbits to decide who goes home.",
    ),
    (
        "The Spice Route",
        (2024, 10, 4),
        "Malayalam",
        "Adventure",
        "UA",
        131,
        "A historian follows a trade map and finds a family secret.",
    ),
    (
        "Rooftop Nights",
        (2024, 10, 25),
        "Telugu",
        "Romance",
        "U",
        123,
        "Neighbours on two rooftops meet every night without ever speaking.",
    ),
    (
        "Broken Compass",
        (2024, 11, 15),
        "English",
        "Thriller",
        "A",
        115,
        "A hiker wakes up lost and realises someone moved the trail markers.",
    ),
    (
        "Chai Tapri Chronicles",
        (2024, 12, 6),
        "Hindi",
        "Comedy",
        "U",
        107,
        "Every customer at one tea stall has a story, and a bet running on the next one.",
    ),
    (
        "The Glass Orchard",
        (2025, 1, 10),
        "English",
        "Fantasy",
        "U",
        121,
        "A girl finds an orchard where each fruit holds a different season.",
    ),
    (
        "Silent Signal",
        (2025, 2, 7),
        "Hindi",
        "Thriller",
        "UA",
        133,
        "A radio operator hears a call for help from a station that closed years ago.",
    ),
    (
        "Marigold Wedding",
        (2025, 3, 7),
        "Marathi",
        "Comedy",
        "U",
        116,
        "Two families, one venue, and a wedding date both of them booked.",
    ),
    (
        "Ember Coast",
        (2025, 4, 4),
        "English",
        "Adventure",
        "UA",
        139,
        "A diving team searches a reef for a wreck that is not on any map.",
    ),
]
assert len(MOVIES) == 20


class Command(BaseCommand):
    help = (
        "Create a studio account (PENDING) with 20 DRAFT movies. Safe to run "
        "again: nothing is duplicated and an existing studio/account is left as is."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        studio, studio_created = Studio.objects.get_or_create(
            name=STUDIO_NAME,
            defaults={
                "legal_name": "Moonlight Pictures Pvt Ltd",
                "contact_email": STUDIO_EMAIL,
                "registration_number": "U92100MH2020PTC000001",
            },
        )

        user = User.objects.filter(username=USERNAME).first()
        user_created = user is None
        if user_created:
            User.objects.create_user(
                username=USERNAME,
                email=STUDIO_EMAIL,
                password=PASSWORD,
                role=User.Role.STUDIO,
                studio=studio,
            )

        created = 0
        for title, ymd, language, genre, cert, minutes, description in MOVIES:
            _, was_created = Movie.objects.get_or_create(
                studio=studio,
                title=title,
                release_date=datetime.date(*ymd),
                defaults={
                    "description": description,
                    "duration_minutes": minutes,
                    "language": language,
                    "genre": genre,
                    "certificate": cert,
                    # DRAFT, like a real upload: hidden until the studio is verified.
                    "status": Movie.Status.DRAFT,
                },
            )
            created += was_created

        self.stdout.write(
            self.style.SUCCESS(
                f"Studio '{studio.name}' ({'created' if studio_created else 'already existed'}, "
                f"status {studio.status}); "
                f"{created} movies created, {len(MOVIES) - created} already existed."
            )
        )
        if user_created:
            self.stdout.write(f"Studio login: {USERNAME} / {PASSWORD}")
        else:
            self.stdout.write(
                f"Studio login '{USERNAME}' already existed (password unchanged)."
            )
