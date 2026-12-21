from wikafkaadapter.kafka.baseproducer import BaseProducer
from wikafkaadapter.utils.singleton import Singleton
from wikafkaadapter.basepydanticproduceradapter import (
    BasePydanticProducerAdapter,
)
import os
from pydantic import BaseModel
from datetime import datetime as dt, timezone


class StudioVerified(BaseModel):
    studio_id: str


@Singleton
class KafkaProducer(BaseProducer):
    producer_conf = {
        "bootstrap.servers": [os.getenv("KAFKA_BOOTSTRAP_SERVER")],
        "client.id": os.getenv("KAFKA_CLIENT_ID"),
    }


class KafkaProducerAdapter(BasePydanticProducerAdapter):
    kafka_producer_class = KafkaProducer
    topics = ["studio-verified"]
    payload_class = StudioVerified

    def push(self, payload_data: StudioVerified):
        try:
            self.produce(
                payload_data.dict(),
                self.topics[0],
                timestamp=dt.now(timezone.utc),
                sync=True,
            )
        except Exception as e:
            print(f"Error occurred while producing message: {e}")
