from wiredisadapter.cache.basecachehandler import BaseCacheHandler
from wiredisadapter.cache.rediscache import RedisCacheAdapter
from wiredisadapter.redispy.baseredispycachehandler import (
    BaseRedisPyCacheHandler,
)


class PageFrequencyTracker(BaseRedisPyCacheHandler):
    """
    Sorted set of cached pages: member = "<page_size>:<page>", score = hits.

    Only page identifiers live here, never page data. The data itself is
    stored through the Django cache (RedisCacheAdapter) by the handler below.
    """

    FREQ_KEY = "movies:list:freq"

    def __init__(self, machine_alias: str = "default"):
        # No expiry: the set only holds small identifiers and is trimmed by
        # MovieBaseCacheHandler.
        super().__init__(
            key=self.FREQ_KEY,
            timeout_in_seconds=None,
            machine_alias=machine_alias,
        )


class MovieBaseCacheHandler(BaseCacheHandler):
    """
    Caches one page of the movie list, keeping at most MAX_CACHED_PAGES pages.

    Eviction is LFU: every cache hit adds 1 to the page's counter; when a new
    page would exceed the limit, the pages with the lowest counters are evicted
    first.

    Usage:
        handler = MovieBaseCacheHandler(page=2, page_size=20)
        data = handler.get_configuration()      # dict, or None on a miss
        if data is None:
            data = build_page()                 # query the DB + serializer
            handler.set_configuration(data)
    """

    BASE_KEY = "movies:list:{0}:{1}"  # {0} = page_size, {1} = page
    TIMEOUT = 300  # 5 min
    MAX_CACHED_PAGES = 50

    def __init__(self, page: int, page_size: int = 20, alias: str = "default"):
        super().__init__(
            key=self.BASE_KEY.format(page_size, page),
            timeout=self.TIMEOUT,
            alias=alias,
        )
        self._member = f"{page_size}:{page}"
        self._tracker = PageFrequencyTracker(machine_alias=alias)

    def get_configuration(self):
        """Return the cached page, or None on a miss. A hit counts as a use."""
        data = RedisCacheAdapter.get(
            self.key, machine_alias=self.machine_alias
        )
        if data is None:
            # The page expired (TTL) or was evicted: drop its counter too, so
            # a dead entry does not take up one of the 50 slots.
            self._tracker.zrem(self._member)
            return None
        self._tracker.zincrby(self._member, 1)
        return data

    def set_configuration(self, content=None):
        """Store a page, evicting the least-used pages if over the limit."""
        if self._tracker.zscore(self._member) is None:
            self._evict_to_make_room()
        super().set_configuration(content)
        # nx: a page that is already tracked keeps its hit count.
        self._tracker.zadd({self._member: 1}, nx=True)

    def invalidate_cache(self):
        super().invalidate_cache()
        self._tracker.zrem(self._member)

    @classmethod
    def invalidate_all(cls, alias: str = "default"):
        """Drop every cached page. Call this when a movie changes."""
        tracker = PageFrequencyTracker(machine_alias=alias)
        for member in tracker.zrange(0, -1):
            RedisCacheAdapter.delete(
                cls._key_for_member(member), machine_alias=alias
            )
        tracker.invalidate_cache()

    def _evict_to_make_room(self):
        # Make room for one new page: after eviction, MAX - 1 pages remain.
        overflow = self._tracker.adapter.zcard(self._tracker.key) - (
            self.MAX_CACHED_PAGES - 1
        )
        if overflow <= 0:
            return
        # ZPOPMIN is atomic, so two workers never evict the same page.
        for member, _score in self._tracker.adapter.zpopmin(
            self._tracker.key, overflow
        ):
            RedisCacheAdapter.delete(
                self._key_for_member(member), machine_alias=self.machine_alias
            )

    @classmethod
    def _key_for_member(cls, member) -> str:
        if isinstance(member, bytes):
            member = member.decode()
        page_size, page = member.split(":")
        return cls.BASE_KEY.format(page_size, page)
