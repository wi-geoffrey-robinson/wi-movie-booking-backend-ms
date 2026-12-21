import logging

from django.db import transaction
from django.db.models.signals import post_delete, post_save

from api.cache.movie_base_cache_handler import MovieBaseCacheHandler
from api.kafka_producer import KafkaProducerAdapter, StudioVerified
from api.models import Movie, MovieActor, MovieDirector, Studio

logger = logging.getLogger(__name__)


def _invalidate_movie_pages():
    try:
        MovieBaseCacheHandler.invalidate_all()
    except Exception:
        logger.exception("could not invalidate the movie list cache")


def invalidate_movie_cache(sender, **kwargs):
    # After commit, so a request cannot re-cache the old rows in between.
    transaction.on_commit(_invalidate_movie_pages)


def _publish_studio_update(studio_id):
    KafkaProducerAdapter().push(StudioVerified(studio_id=str(studio_id)))


def publish_studio_update(sender, instance, created, **kwargs):
    """Every saved update to a studio sends a Kafka message; a new studio does not.

    Runs for any Studio.save(): the Django admin, the shell, any view.
    QuerySet.update() skips signals, so it sends nothing.
    """
    if created:
        return
    studio_id = instance.pk
    # After the commit, so a rolled-back save never sends a message.
    transaction.on_commit(lambda: _publish_studio_update(studio_id))


def connect():
    post_save.connect(
        publish_studio_update,
        sender=Studio,
        dispatch_uid="publish_studio_update",
    )
    for model in (Movie, MovieActor, MovieDirector):
        for signal in (post_save, post_delete):
            signal.connect(
                invalidate_movie_cache,
                sender=model,
                dispatch_uid=f"invalidate_movie_cache_{signal_name(signal)}_{model.__name__}",
            )


def signal_name(signal):
    return "save" if signal is post_save else "delete"
