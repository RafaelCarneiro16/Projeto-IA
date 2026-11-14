from django.urls import path

from . import views

app_name = "assistant"
urlpatterns = [
    path("", views.index, name="index"),
    path("conversas/", views.start_conversation, name="start_conversation"),
]
