import logging

from django.db import transaction
from django.db.models.signals import post_delete, post_save

from api.cache.movie_base_cache_handler import MovieBaseCacheHandler
from api.models import Movie, MovieActor, MovieDirector

logger = logging.getLogger(__name__)


def _invalidate_movie_pages():
    try:
        MovieBaseCacheHandler.invalidate_all()
    except Exception:
        logger.exception("could not invalidate the movie list cache")


def invalidate_movie_cache(sender, **kwargs):
    # After commit, so a request cannot re-cache the old rows in between.
    transaction.on_commit(_invalidate_movie_pages)


def connect():
    for model in (Movie, MovieActor, MovieDirector):
        for signal in (post_save, post_delete):
            signal.connect(
                invalidate_movie_cache,
                sender=model,
                dispatch_uid=f"invalidate_movie_cache_{signal_name(signal)}_{model.__name__}",
            )


def signal_name(signal):
    return "save" if signal is post_save else "delete"
