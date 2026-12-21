from django.urls import path
from api import views

callback_urls = [path("health/", views.HealthView.as_view(), name="health")]

auth_urls = [
    path("auth/register/", views.RegisterView.as_view(), name="register"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/logout/", views.LogoutView.as_view(), name="logout"),
]

movie_urls = [
    path("movies/", views.MovieListView.as_view(), name="movie-list"),
]

urlpatterns = callback_urls + auth_urls + movie_urls
