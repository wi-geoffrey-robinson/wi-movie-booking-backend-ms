import json
import logging
from datetime import datetime

import pytest
from pydantic import ValidationError

from api.kafka_producer import (
    KafkaProducer,
    MovieUpdated,
    MovieUpdatedAdapter,
)


def make_payload(**overrides):
    data = dict(
        movie_id=7,
        studio_id=3,
        status="DRAFT",
        changed_fields=["title"],
        updated_at="2026-12-21T08:00:00+00:00",
    )
    data.update(overrides)
    return MovieUpdated(**data)


class TestPayload:
    def test_requires_movie_id_and_changed_fields(self):
        with pytest.raises(ValidationError):
            MovieUpdated(status="DRAFT", updated_at="x")

    def test_studio_is_optional(self):
        assert make_payload(studio_id=None).studio_id is None


class TestProducerConfig:
    def test_broker_and_client_id_are_plain_strings(self):
        conf = KafkaProducer.producer_conf
        # A list or None here makes confluent-kafka build a broken address.
        assert isinstance(conf["bootstrap.servers"], str)
        assert isinstance(conf["client.id"], str)

    def test_env_var_overrides_the_default(self, monkeypatch):
        import importlib

        from api import kafka_producer

        monkeypatch.setenv("KAFKA_BOOTSTRAP_SERVER", "kafka:9092")
        monkeypatch.setenv("KAFKA_CLIENT_ID", "svc-1")
        try:
            reloaded = importlib.reload(kafka_producer)
            assert reloaded.KafkaProducer.producer_conf == {
                "bootstrap.servers": "kafka:9092",
                "client.id": "svc-1",
            }
        finally:
            monkeypatch.undo()
            importlib.reload(kafka_producer)


class TestAdapter:
    def test_targets_the_movie_updated_topic(self):
        assert MovieUpdatedAdapter.topics == ["movie-updated"]

    def test_push_calls_produce_with_the_payload(self, monkeypatch):
        calls = []
        monkeypatch.setattr(
            MovieUpdatedAdapter,
            "produce",
            lambda self, **kwargs: calls.append(kwargs),
        )
        MovieUpdatedAdapter(make_payload()).push()

        (call,) = calls
        assert call["payload"]["movie_id"] == 7
        assert call["payload"]["changed_fields"] == ["title"]
        assert call["message_type"] == "movie_updated"
        assert call["sync"] is False
        assert isinstance(call["timestamp"], datetime)
        assert call["timestamp"].tzinfo is not None

    def test_push_never_raises_and_logs_the_error(self, monkeypatch, caplog):
        def boom(self, **kwargs):
            raise ConnectionError("broker down")

        monkeypatch.setattr(MovieUpdatedAdapter, "produce", boom)
        with caplog.at_level(logging.ERROR):
            MovieUpdatedAdapter(make_payload()).push()  # must not raise
        assert "Adapter push failed" in caplog.text

    def test_envelope_is_valid_json(self):
        """Build the envelope the library would send, without a broker."""
        adapter = MovieUpdatedAdapter(make_payload())
        payload = adapter.get_payload(
            adapter.get_payload_class(), make_payload().dict()
        )
        message = adapter.get_message(
            adapter.get_message_class(), payload, message_type="movie_updated"
        )
        body = json.loads(json.dumps(message.to_dict()))
        assert set(body) == {"payload", "message_type", "timestamp"}
        assert body["message_type"] == "movie_updated"
        assert body["payload"]["movie_id"] == 7
