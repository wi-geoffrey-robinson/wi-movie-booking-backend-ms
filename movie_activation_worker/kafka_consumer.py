import logging
import os
import time
from contextlib import closing

import psycopg2
from pydantic import BaseModel
from wikafkaadapter.kafka.basepydanticconsumer import BasePydanticConsumer
from wikafkaadapter.kafka.types import PydanticMessage

logger = logging.getLogger(__name__)


class KafkaTopic:
    # Same topic the app's KafkaProducerAdapter publishes to.
    STUDIO_VERIFIED = "studio_verified"


class StudioVerified(BaseModel):
    """Must match the producer's payload in app/api/kafka_producer.py."""

    studio_id: str


# Publishes a verified studio's drafts. The EXISTS check ignores a stale event:
# if the studio was suspended again before we got here, nothing is published.
# updated_at is set by hand because raw SQL skips Django's auto_now.
ACTIVATE_MOVIES_SQL = """
    UPDATE api_movie
       SET status = 'PUBLISHED', updated_at = now()
     WHERE studio_id = %(studio_id)s
       AND status = 'DRAFT'
       AND EXISTS (
            SELECT 1 FROM api_studio
             WHERE id = %(studio_id)s AND status = 'VERIFIED'
       )
"""

DB_ATTEMPTS = 3
DB_RETRY_DELAY_SECONDS = 2


def db_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "wiexperimentaldb"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", "postgres"),
        connect_timeout=5,
    )


class StudioVerifiedConsumer(BasePydanticConsumer):
    config = {
        # A plain string: a list makes confluent-kafka fail to resolve the broker.
        "bootstrap.servers": os.getenv(
            "KAFKA_BOOTSTRAP_SERVER", "127.0.0.1:9092"
        ),
        "group.id": "movie-activation-worker-StudioVerifiedConsumer",
        "enable.auto.commit": True,
        # earliest: events sent before the worker first started are not skipped.
        "auto.offset.reset": "earliest",
        "auto.commit.interval.ms": 1000,
    }
    topics = [KafkaTopic.STUDIO_VERIFIED]
    payload_class = StudioVerified
    message_class = PydanticMessage

    def activate_movies(self, studio_id: int) -> int:
        """Publish the studio's DRAFT movies. Returns how many were published."""
        last_error = None
        for attempt in range(1, DB_ATTEMPTS + 1):
            try:
                with closing(db_connection()) as conn:
                    with (
                        conn
                    ):  # one transaction: commit, or roll back on error
                        with conn.cursor() as cur:
                            cur.execute(
                                ACTIVATE_MOVIES_SQL, {"studio_id": studio_id}
                            )
                            return cur.rowcount
            except psycopg2.OperationalError as e:
                last_error = e
                logger.warning(
                    "DB unavailable (attempt %s/%s): %s",
                    attempt,
                    DB_ATTEMPTS,
                    e,
                )
                if attempt < DB_ATTEMPTS:
                    time.sleep(DB_RETRY_DELAY_SECONDS)
        raise last_error

    def handle_message(self, message: PydanticMessage):
        payload = message.payload  # already a StudioVerified
        try:
            studio_id = int(payload.studio_id)
        except ValueError:
            logger.error("Skipping event with a bad studio_id: %r", payload)
            return

        published = self.activate_movies(studio_id)
        logger.info(
            "studio %s verified: published %s movie(s)", studio_id, published
        )
