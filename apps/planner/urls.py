from django.urls import path

from . import views

app_name = "planner"
urlpatterns = [
    path("rotina/", views.routine, name="routine"),
    path("ritmo/", views.style, name="style"),
]
