from django.urls import path
from api import views

callback_urls = [path("health/", views.HealthView.as_view(), name="health")]

auth_urls = [
    path("auth/register/", views.RegisterView.as_view(), name="register"),
    path(
        "auth/register/studio/",
        views.RegisterStudioView.as_view(),
        name="register-studio",
    ),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/logout/", views.LogoutView.as_view(), name="logout"),
]

movie_urls = [
    path("movies/", views.MovieListView.as_view(), name="movie-list"),
]

studio_urls = [
    path("studios/", views.StudioListCreateView.as_view(), name="studio-list"),
    path(
        "studios/<int:pk>/",
        views.StudioDetailView.as_view(),
        name="studio-detail",
    ),
]

urlpatterns = callback_urls + auth_urls + movie_urls + studio_urls
