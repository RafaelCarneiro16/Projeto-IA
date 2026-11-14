from django.urls import path

from apps.core.crud import edit_record, delete_record
from . import views
from .forms import EventForm
from .models import Event

app_name = "calendar_app"
urlpatterns = [
    path("", views.index, name="index"),
    path("eventos/", views.events, name="events"),
    path("eventos/novo/", edit_record, {"model": Event, "form_class": EventForm, "title": "Novo compromisso", "return_name": "calendar_app:index"}, name="event_create"),
    path("eventos/<int:pk>/editar/", edit_record, {"model": Event, "form_class": EventForm, "title": "Editar compromisso", "return_name": "calendar_app:index"}, name="event_edit"),
    path("eventos/<int:pk>/excluir/", delete_record, {"model": Event, "return_name": "calendar_app:index"}, name="event_delete"),
]
