import datetime

from django.core.management.base import BaseCommand
from django.db import transaction

from api.models import (
    Actor,
    Director,
    Movie,
    MovieActor,
    MovieDirector,
)

# (title, release date, language, genre, certificate, minutes, description,
#  directors, actors)
MOVIES = [
    (
        "Dangal",
        (2016, 12, 23),
        "Hindi",
        "Drama",
        "UA",
        161,
        "A former wrestler trains his daughters to become world-class champions.",
        ["Nitesh Tiwari"],
        ["Aamir Khan", "Fatima Sana Shaikh"],
    ),
    (
        "3 Idiots",
        (2009, 12, 25),
        "Hindi",
        "Comedy",
        "UA",
        170,
        "Three engineering students question what education is really for.",
        ["Rajkumar Hirani"],
        ["Aamir Khan", "R. Madhavan"],
    ),
    (
        "Lagaan",
        (2001, 6, 15),
        "Hindi",
        "Drama",
        "U",
        224,
        "Villagers stake their tax on a cricket match against their rulers.",
        ["Ashutosh Gowariker"],
        ["Aamir Khan", "Gracy Singh"],
    ),
    (
        "Zindagi Na Milegi Dobara",
        (2011, 7, 15),
        "Hindi",
        "Comedy",
        "UA",
        155,
        "Three friends take a road trip across Spain before one of them marries.",
        ["Zoya Akhtar"],
        ["Hrithik Roshan", "Farhan Akhtar"],
    ),
    (
        "Gully Boy",
        (2019, 2, 14),
        "Hindi",
        "Drama",
        "UA",
        153,
        "A young man from a Mumbai slum finds his voice as a rapper.",
        ["Zoya Akhtar"],
        ["Ranveer Singh", "Alia Bhatt"],
    ),
    (
        "Andhadhun",
        (2018, 10, 5),
        "Hindi",
        "Thriller",
        "UA",
        139,
        "A pianist pretending to be blind witnesses a murder.",
        ["Sriram Raghavan"],
        ["Ayushmann Khurrana", "Tabu"],
    ),
    (
        "Piku",
        (2015, 5, 8),
        "Hindi",
        "Comedy",
        "U",
        123,
        "A daughter and her demanding father take a road trip to Kolkata.",
        ["Shoojit Sircar"],
        ["Amitabh Bachchan", "Deepika Padukone"],
    ),
    (
        "Baahubali: The Beginning",
        (2015, 7, 10),
        "Telugu",
        "Action",
        "UA",
        159,
        "A young man discovers his royal lineage and a kingdom's secret.",
        ["S. S. Rajamouli"],
        ["Prabhas", "Rana Daggubati"],
    ),
    (
        "RRR",
        (2022, 3, 25),
        "Telugu",
        "Action",
        "UA",
        187,
        "Two revolutionaries form an unlikely friendship in the 1920s.",
        ["S. S. Rajamouli"],
        ["N. T. Rama Rao Jr.", "Ram Charan"],
    ),
    (
        "Vikram",
        (2022, 6, 3),
        "Tamil",
        "Action",
        "UA",
        175,
        "A special agent investigates a string of masked killings.",
        ["Lokesh Kanagaraj"],
        ["Kamal Haasan", "Vijay Sethupathi"],
    ),
    (
        "Kaithi",
        (2019, 10, 25),
        "Tamil",
        "Thriller",
        "UA",
        145,
        "A just-released convict races through one night to reach his daughter.",
        ["Lokesh Kanagaraj"],
        ["Karthi", "Narain"],
    ),
    (
        "Super Deluxe",
        (2019, 3, 29),
        "Tamil",
        "Drama",
        "A",
        176,
        "Four interlinked stories unfold over a single chaotic day.",
        ["Thiagarajan Kumararaja"],
        ["Vijay Sethupathi", "Fahadh Faasil"],
    ),
    (
        "Drishyam",
        (2013, 12, 19),
        "Malayalam",
        "Thriller",
        "UA",
        160,
        "A cable operator protects his family after an accident.",
        ["Jeethu Joseph"],
        ["Mohanlal", "Meena"],
    ),
    (
        "Manjummel Boys",
        (2024, 2, 22),
        "Malayalam",
        "Thriller",
        "UA",
        135,
        "A group of friends on a holiday face a rescue in the Guna Caves.",
        ["Chidambaram"],
        ["Soubin Shahir", "Sreenath Bhasi"],
    ),
    (
        "Kantara",
        (2022, 9, 30),
        "Kannada",
        "Thriller",
        "UA",
        148,
        "A village, its guardian spirit and a forest dispute collide.",
        ["Rishab Shetty"],
        ["Rishab Shetty", "Sapthami Gowda"],
    ),
    (
        "The Shawshank Redemption",
        (1994, 9, 23),
        "English",
        "Drama",
        "A",
        142,
        "A banker serving a life sentence befriends a fellow inmate.",
        ["Frank Darabont"],
        ["Tim Robbins", "Morgan Freeman"],
    ),
    (
        "The Godfather",
        (1972, 3, 24),
        "English",
        "Crime",
        "A",
        175,
        "An aging crime boss hands his empire to a reluctant son.",
        ["Francis Ford Coppola"],
        ["Marlon Brando", "Al Pacino"],
    ),
    (
        "Pulp Fiction",
        (1994, 10, 14),
        "English",
        "Crime",
        "A",
        154,
        "Intertwined stories of hitmen, a boxer and a gangster's wife.",
        ["Quentin Tarantino"],
        ["John Travolta", "Samuel L. Jackson"],
    ),
    (
        "The Dark Knight",
        (2008, 7, 18),
        "English",
        "Action",
        "UA",
        152,
        "Batman faces the Joker, who pushes Gotham into chaos.",
        ["Christopher Nolan"],
        ["Christian Bale", "Heath Ledger"],
    ),
    (
        "Inception",
        (2010, 7, 16),
        "English",
        "Sci-Fi",
        "UA",
        148,
        "A thief who steals secrets from dreams takes on one last job.",
        ["Christopher Nolan"],
        ["Leonardo DiCaprio", "Tom Hardy"],
    ),
    (
        "Interstellar",
        (2014, 11, 7),
        "English",
        "Sci-Fi",
        "UA",
        169,
        "Explorers travel through a wormhole to find humanity a new home.",
        ["Christopher Nolan"],
        ["Matthew McConaughey", "Anne Hathaway"],
    ),
    (
        "Mad Max: Fury Road",
        (2015, 5, 15),
        "English",
        "Action",
        "A",
        120,
        "A drifter and a rebel soldier race across a desert wasteland.",
        ["George Miller"],
        ["Tom Hardy", "Charlize Theron"],
    ),
    (
        "Coco",
        (2017, 11, 22),
        "English",
        "Animation",
        "U",
        105,
        "A boy who dreams of music enters the Land of the Dead.",
        ["Lee Unkrich"],
        ["Anthony Gonzalez", "Gael García Bernal"],
    ),
    (
        "Parasite",
        (2019, 5, 30),
        "Korean",
        "Thriller",
        "A",
        132,
        "A poor family schemes its way into a wealthy household.",
        ["Bong Joon-ho"],
        ["Song Kang-ho", "Choi Woo-shik"],
    ),
    (
        "Spirited Away",
        (2001, 7, 20),
        "Japanese",
        "Animation",
        "U",
        125,
        "A girl wanders into a world of spirits and must free her parents.",
        ["Hayao Miyazaki"],
        ["Rumi Hiiragi", "Miyu Irino"],
    ),
    (
        "Amélie",
        (2001, 4, 25),
        "French",
        "Romance",
        "A",
        122,
        "A shy Parisian waitress quietly improves the lives around her.",
        ["Jean-Pierre Jeunet"],
        ["Audrey Tautou", "Mathieu Kassovitz"],
    ),
]


class Command(BaseCommand):
    help = (
        "Insert sample movies with their actors and directors. "
        "Safe to run more than once: existing rows are left untouched."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        created_movies = 0
        for (
            title,
            ymd,
            language,
            genre,
            cert,
            minutes,
            description,
            directors,
            actors,
        ) in MOVIES:
            movie, created = Movie.objects.get_or_create(
                title=title,
                release_date=datetime.date(*ymd),
                defaults={
                    "description": description,
                    "duration_minutes": minutes,
                    "language": language,
                    "genre": genre,
                    "certificate": cert,
                    "status": Movie.Status.PUBLISHED,
                },
            )
            created_movies += created
            for name in directors:
                director, _ = Director.objects.get_or_create(name=name)
                MovieDirector.objects.get_or_create(
                    movie=movie, director=director
                )
            for name in actors:
                actor, _ = Actor.objects.get_or_create(name=name)
                MovieActor.objects.get_or_create(movie=movie, actor=actor)

        self.stdout.write(
            self.style.SUCCESS(
                f"{created_movies} movies created, "
                f"{len(MOVIES) - created_movies} already existed "
                f"({Movie.objects.count()} movies total)."
            )
        )
