# from django.conf.urls import include, url
from django.urls import path, include

# NOTE: The cluster_name in path if required.
urlpatterns = [
    path(
        "api/experimental/",
        include("wi-experimental-ms.urls"),
    ),
]
