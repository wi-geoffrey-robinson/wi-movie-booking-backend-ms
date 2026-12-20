from django.urls import path
from api import views

callback_urls = [path("health/", views.HealthView.as_view(), name="health")]

auth_urls = [
    path("auth/register/", views.RegisterView.as_view(), name="register"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/logout/", views.LogoutView.as_view(), name="logout"),
]

urlpatterns = callback_urls + auth_urls
