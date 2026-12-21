from wikafkaadapter.kafka.baseproducer import BaseProducer
from wikafkaadapter.utils.singleton import Singleton
from wikafkaadapter.basepydanticproduceradapter import (
    BasePydanticProducerAdapter,
)
import os
from pydantic import BaseModel
from datetime import datetime as dt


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
    kafka_producer_class = KafkaProducer
    topics = ["studio-verified"]
    payload_class = StudioVerified

    def push(self, payload_data: StudioVerified):
        try:
            self.produce(
                payload_data.dict(),
                self.topics[0],
                timestamp=dt.now().astimezone().tzinfo,
                sync=True,
            )
        except Exception as e:
            print(f"Error occurred while producing message: {e}")
