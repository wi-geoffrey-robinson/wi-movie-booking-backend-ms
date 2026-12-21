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
        "bootstrap.servers": [os.getenv("KAFKA_BOOTSTRAP_SERVER")],
        "client.id": os.getenv("KAFKA_CLIENT_ID"),
    }


class KafkaProducerAdapter(BasePydanticProducerAdapter):
    kafka_producer = KafkaProducer()
    topics = ["studio-verified"]
    payload_class = StudioVerified
