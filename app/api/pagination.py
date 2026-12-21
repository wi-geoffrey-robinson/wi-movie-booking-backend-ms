from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """At most 10 entries per page. ?page_size= can ask for fewer, never more."""

    page_size = 10
    page_size_query_param = "page_size"  # ?page_size=5
    max_page_size = 10  # requests for more are silently capped to 10
