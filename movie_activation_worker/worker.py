"""
Movie activation worker.

Listens for `studio_verified` events and publishes that studio's draft movies.

    uv run python worker.py

Environment (defaults suit the local docker-compose, with ports published):
    KAFKA_BOOTSTRAP_SERVER   127.0.0.1:9092
    POSTGRES_HOST/PORT/DB/USER/PASSWORD   localhost / 5432 / wiexperimentaldb / postgres / postgres
"""

import logging

from kafka_consumer import StudioVerifiedConsumer

logger = logging.getLogger("movie_activation_worker")


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logger.info("starting StudioVerifiedConsumer")
    try:
        StudioVerifiedConsumer().consume()
    except KeyboardInterrupt:
        logger.info("stopped")
    except Exception:
        logger.exception("consumer crashed")
        raise


if __name__ == "__main__":
    main()
