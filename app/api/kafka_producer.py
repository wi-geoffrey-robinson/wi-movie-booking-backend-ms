from wikafkaadapter.kafka.baseproducer import BaseProducer
from wikafkaadapter.utils.singleton import Singleton
from wikafkaadapter.basepydanticproduceradapter import (
    BasePydanticProducerAdapter,
)
import os
from pydantic import BaseModel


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
    # TODO: finish wiring this adapter.
    #  - `kafka_producer = KafkaProducer()` is the wrong attribute: the library
    #    reads `kafka_producer_class`, so use `kafka_producer_class = KafkaProducer`
    #    (the class, not an instance, so no connection opens at import time).
    #  - add `__init__(self, payload_data)` and a `push()` that calls
    #    `self.produce(payload=..., message_type=..., timestamp=..., sync=False)`
    #    inside try/except and logs the error.
    #  - for movie updates add a payload model (movie_id, studio_id, status,
    #    changed_fields, updated_at as str) and an adapter on a "movie-updated" topic.
    kafka_producer = KafkaProducer()
    topics = ["studio-verified"]
    payload_class = StudioVerified
