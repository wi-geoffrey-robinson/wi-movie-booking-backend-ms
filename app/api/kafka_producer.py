from wikafkaadapter.kafka.baseproducer import BaseProducer
from wikafkaadapter.utils.singleton import Singleton
from wikafkaadapter.basepydanticproduceradapter import (
    BasePydanticProducerAdapter,
)
import logging
import os
from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class StudioVerified(BaseModel):
    studio_id: str


@Singleton
class KafkaProducer(BaseProducer):
    producer_conf = {
        # Plain strings: confluent-kafka turns a list into the text "['host:9092']"
        # and then silently fails to resolve the broker.
        "bootstrap.servers": os.getenv(
            "KAFKA_BOOTSTRAP_SERVER", "127.0.0.1:9092"
        ),
        "client.id": os.getenv("KAFKA_CLIENT_ID", "wi-experimental-ms"),
    }


class KafkaProducerAdapter(BasePydanticProducerAdapter):
    kafka_producer = KafkaProducer()
    topics = ["studio-verified"]
    payload_class = StudioVerified


class MovieUpdated(BaseModel):
    """Sent when a studio edits a movie.

    Keep fields JSON-friendly (str/int/list): the library serialises with
    json.dumps, which cannot handle datetime or Decimal.
    """

    movie_id: int
    studio_id: Optional[int] = None
    status: str
    changed_fields: List[str]
    updated_at: str  # ISO 8601


class MovieUpdatedAdapter(BasePydanticProducerAdapter):
    kafka_producer_class = KafkaProducer  # the shared singleton above
    topics = ["movie-updated"]
    payload_class = MovieUpdated
    MESSAGE_TYPE = "movie_updated"

    def __init__(self, payload_data: MovieUpdated):
        self.payload_data = payload_data

    def push(self) -> None:
        """Publish without blocking. Errors are logged, never raised."""
        try:
            self.produce(
                payload=self.payload_data.dict(),
                message_type=self.MESSAGE_TYPE,
                timestamp=datetime.now(timezone.utc),
                sync=False,
            )
        except Exception as e:
            logger.error(f"Adapter push failed | {e}", exc_info=True)
