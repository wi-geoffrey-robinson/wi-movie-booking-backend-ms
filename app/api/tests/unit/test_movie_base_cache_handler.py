import pytest

from api.cache import movie_base_cache_handler as mod
from api.cache.movie_base_cache_handler import MovieBaseCacheHandler


class FakeRedis:
    """Minimal sorted set + key store standing in for Redis."""

    def __init__(self):
        self.store = {}
        self.scores = {}

    def zcard(self, _key):
        return len(self.scores)

    def zpopmin(self, _key, count):
        lowest = sorted(self.scores.items(), key=lambda kv: (kv[1], kv[0]))[
            :count
        ]
        for member, _ in lowest:
            del self.scores[member]
        return [(m.encode(), float(s)) for m, s in lowest]


class FakeTracker:
    def __init__(self, redis):
        self.key = "freq"
        self.adapter = redis
        self._r = redis

    def zscore(self, member):
        return self._r.scores.get(member)

    def zincrby(self, member, amount):
        self._r.scores[member] = self._r.scores.get(member, 0) + amount

    def zadd(self, content, nx=False):
        for member, score in content.items():
            if not (nx and member in self._r.scores):
                self._r.scores[member] = score

    def zrem(self, member):
        self._r.scores.pop(member, None)

    def zrange(self, start, end):
        return list(self._r.scores)

    def invalidate_cache(self):
        self._r.scores.clear()


@pytest.fixture
def redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(
        mod, "PageFrequencyTracker", lambda machine_alias: FakeTracker(fake)
    )
    monkeypatch.setattr(
        mod.RedisCacheAdapter,
        "set",
        staticmethod(
            lambda key, value, timeout=None, machine_alias="default": fake.store.__setitem__(
                key, value
            )
            or True
        ),
    )
    monkeypatch.setattr(
        mod.RedisCacheAdapter,
        "get",
        staticmethod(lambda key, machine_alias="default": fake.store.get(key)),
    )
    monkeypatch.setattr(
        mod.RedisCacheAdapter,
        "delete",
        staticmethod(
            lambda key, machine_alias="default": fake.store.pop(key, None)
        ),
    )
    return fake


def put(page, content=None, filters=None):
    MovieBaseCacheHandler(page, filters=filters).set_configuration(
        content or {"page": page}
    )


class TestMovieBaseCacheHandler:
    def test_miss_returns_none_then_hit_returns_data(self, redis):
        assert MovieBaseCacheHandler(1).get_configuration() is None
        put(1)
        assert MovieBaseCacheHandler(1).get_configuration() == {"page": 1}

    def test_never_more_than_50_pages(self, redis):
        for page in range(1, 80):
            put(page)
        assert len(redis.scores) == 50
        assert len(redis.store) == 50

    def test_least_frequently_used_page_is_evicted(self, redis):
        for page in range(1, 51):
            put(page)
        for page in range(2, 51):  # every page except 1 gets a hit
            MovieBaseCacheHandler(page).get_configuration()
        put(51)
        assert MovieBaseCacheHandler(1).get_configuration() is None
        assert MovieBaseCacheHandler(2).get_configuration() == {"page": 2}
        assert MovieBaseCacheHandler(51).get_configuration() == {"page": 51}

    def test_rewriting_a_cached_page_keeps_its_hits_and_does_not_evict(
        self, redis
    ):
        for page in range(1, 51):
            put(page)
        MovieBaseCacheHandler(7).get_configuration()
        put(7, {"page": 7, "fresh": True})
        assert len(redis.scores) == 50
        assert redis.scores["20:all:7"] == 2

    def test_expired_page_frees_its_slot(self, redis):
        put(1)
        del redis.store["movies:list:20:all:1"]  # simulate TTL expiry
        assert MovieBaseCacheHandler(1).get_configuration() is None
        assert "20:all:1" not in redis.scores

    def test_invalidate_all_clears_everything(self, redis):
        for page in range(1, 6):
            put(page)
        MovieBaseCacheHandler.invalidate_all()
        assert redis.store == {}
        assert redis.scores == {}


class TestFilters:
    def test_no_filters_use_all_segment(self, redis):
        put(1)
        assert "movies:list:20:all:1" in redis.store

    def test_filter_order_and_case_do_not_change_the_key(self):
        a = MovieBaseCacheHandler.filters_key(
            {"actor": 5, "language": "Hindi"}
        )
        b = MovieBaseCacheHandler.filters_key(
            {"language": "hindi", "actor": "5"}
        )
        assert a == b != "all"

    def test_multi_value_filters_are_order_independent(self):
        a = MovieBaseCacheHandler.filters_key({"genre": ["drama", "action"]})
        b = MovieBaseCacheHandler.filters_key({"genre": ["action", "drama"]})
        assert a == b

    def test_unknown_and_empty_params_are_ignored(self):
        assert (
            MovieBaseCacheHandler.filters_key({"foo": "1", "actor": ""})
            == "all"
        )
        assert MovieBaseCacheHandler.filters_key(None) == "all"
        assert MovieBaseCacheHandler.filters_key({"actor": 5, "foo": 1}) == (
            MovieBaseCacheHandler.filters_key({"actor": 5})
        )

    def test_different_filters_get_different_keys(self):
        assert MovieBaseCacheHandler.filters_key({"actor": 5}) != (
            MovieBaseCacheHandler.filters_key({"actor": 6})
        )
        assert MovieBaseCacheHandler.filters_key({"actor": 5}) != (
            MovieBaseCacheHandler.filters_key({"director": 5})
        )

    def test_filtered_page_is_not_served_for_unfiltered_request(self, redis):
        put(1, {"only": "actor 5"}, filters={"actor": 5})
        assert MovieBaseCacheHandler(1).get_configuration() is None
        assert MovieBaseCacheHandler(
            1, filters={"actor": 5}
        ).get_configuration() == {"only": "actor 5"}

    def test_limit_of_50_applies_across_all_filters(self, redis):
        for actor in range(1, 80):
            put(1, filters={"actor": actor})
        assert len(redis.scores) == 50
        assert len(redis.store) == 50

    def test_eviction_deletes_the_filtered_page_data(self, redis):
        put(1, filters={"actor": 1})  # lowest hits, will be evicted
        for actor in range(2, 51):
            put(1, filters={"actor": actor})
            MovieBaseCacheHandler(
                1, filters={"actor": actor}
            ).get_configuration()
        put(1, filters={"actor": 99})
        assert (
            MovieBaseCacheHandler(1, filters={"actor": 1}).get_configuration()
            is None
        )
        assert len(redis.store) == 50
