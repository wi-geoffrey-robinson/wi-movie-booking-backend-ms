from django.urls import path
from api import views

callback_urls = [path("health/", views.HealthView.as_view(), name="health")]

urlpatterns = callback_urls
