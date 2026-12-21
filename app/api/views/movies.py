import logging
from collections import OrderedDict
from functools import cached_property

from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.utils.urls import remove_query_param, replace_query_param

from api.cache.movie_base_cache_handler import MovieBaseCacheHandler
from api.models import Movie
from api.pagination import StandardPagination
from api.permissions import IsStudioUser
from api.serializers import (
    MovieCreateSerializer,
    MovieFilterSerializer,
    MovieSerializer,
)

logger = logging.getLogger(__name__)


class MovieListView(ListCreateAPIView):
    """
    GET: paginated list of published movies, cached per page and filter combination.
    POST: a studio account uploads one movie. It is stored as a DRAFT owned by
    the caller's studio and stays out of the public list.

    Query parameters:
        page, page_size            pagination (10 per page; page_size can only lower it)
        actor, director            id of an actor / director
        genre, language            case-insensitive match
        ordering                   release_date, -release_date, title, -title

    The response carries `X-Cache: HIT` when the page came from Redis and
    `X-Cache: MISS` when it was read from the database. If Redis is down the
    endpoint still works, it just always reads from the database.
    """

    serializer_class = MovieSerializer
    pagination_class = StandardPagination
    DEFAULT_ORDERING = "-release_date"

    def get_serializer_class(self):
        if self.request.method == "POST":
            return MovieCreateSerializer
        return MovieSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsStudioUser()]
        return super().get_permissions()

    @cached_property
    def filters(self) -> dict:
        serializer = MovieFilterSerializer(data=self.request.query_params)
        serializer.is_valid(raise_exception=True)  # invalid -> 400
        return dict(serializer.validated_data)

    def get_queryset(self):
        filters = self.filters
        queryset = Movie.objects.filter(
            is_active=True, status=Movie.Status.PUBLISHED
        ).prefetch_related("actors", "directors")
        if "actor" in filters:
            queryset = queryset.filter(actors__id=filters["actor"])
        if "director" in filters:
            queryset = queryset.filter(directors__id=filters["director"])
        if "genre" in filters:
            queryset = queryset.filter(genre__iexact=filters["genre"])
        if "language" in filters:
            queryset = queryset.filter(language__iexact=filters["language"])
        # "id" as a tiebreaker keeps page boundaries stable.
        return queryset.order_by(
            filters.get("ordering", self.DEFAULT_ORDERING), "id"
        )

    def list(self, request, *args, **kwargs):
        filters = self.filters  # validates the query string first
        paginator = self.paginator
        page_size = paginator.get_page_size(request)
        page = self._cacheable_page_number(request, paginator)
        if page is None:
            # e.g. ?page=last or ?page=abc: let DRF handle it, don't cache.
            return self._miss(super().list(request, *args, **kwargs))

        handler = self._make_handler(page, page_size, filters)
        cached = self._cache_get(handler)
        if cached is not None:
            payload = self._payload(
                request, paginator, cached, page, page_size
            )
            return self._with_header(Response(payload), "HIT")

        response = super().list(
            request, *args, **kwargs
        )  # 404 if page is out of range
        self._cache_set(
            handler,
            {
                "count": response.data["count"],
                "results": [dict(item) for item in response.data["results"]],
            },
        )
        return self._miss(response)

    @staticmethod
    def _cacheable_page_number(request, paginator):
        raw = request.query_params.get(paginator.page_query_param, "1")
        return int(raw) if raw.isdigit() and int(raw) >= 1 else None

    @staticmethod
    def _payload(request, paginator, cached, page, page_size):
        """Rebuild the DRF page envelope. Links are built per request so a
        cached page never carries another client's host or query string."""
        url = request.build_absolute_uri()
        param = paginator.page_query_param
        count = cached["count"]
        next_link = (
            replace_query_param(url, param, page + 1)
            if page * page_size < count
            else None
        )
        if page == 1:
            previous_link = None
        elif page == 2:
            previous_link = remove_query_param(url, param)
        else:
            previous_link = replace_query_param(url, param, page - 1)
        return OrderedDict(
            [
                ("count", count),
                ("next", next_link),
                ("previous", previous_link),
                ("results", cached["results"]),
            ]
        )

    @staticmethod
    def _with_header(response, value):
        response["X-Cache"] = value
        return response

    def _miss(self, response):
        return self._with_header(response, "MISS")

    @staticmethod
    def _make_handler(page, page_size, filters):
        # Building the handler opens a Redis connection, so it can fail too.
        try:
            return MovieBaseCacheHandler(page, page_size, filters)
        except Exception:
            logger.exception(
                "movie list cache unavailable; using the database"
            )
            return None

    @staticmethod
    def _cache_get(handler):
        if handler is None:
            return None
        try:
            return handler.get_configuration()
        except Exception:
            logger.exception(
                "movie list cache read failed; using the database"
            )
            return None

    @staticmethod
    def _cache_set(handler, payload):
        if handler is None:
            return
        try:
            handler.set_configuration(payload)
        except Exception:
            logger.exception("movie list cache write failed")
