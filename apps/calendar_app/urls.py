from django.urls import path

from apps.core.crud import edit_record, delete_record
from . import views
from . import activity_views
from . import learning_views
from .routine_configuration import configure
from .forms import EventForm
from .models import Event

app_name = "calendar_app"
urlpatterns = [
    path("", views.index, name="index"),
    path('rotina/configurar/',configure,name='routine_configure'),
    path("eventos/", views.events, name="events"),
    path("eventos/novo/",activity_views.edit,name='event_create'),
    path("eventos/<int:pk>/editar/",activity_views.edit,name='event_edit'),
    path('eventos/<int:pk>/',activity_views.detail,name='detail'),
    path('eventos/<int:pk>/situacao/',activity_views.status,name='status'),
    path('eventos/<int:pk>/mover/',activity_views.move,name='move'),
    path('eventos/<int:pk>/replanejar/',activity_views.replan,name='replan'),
    path('checklist/<int:pk>/',activity_views.checklist,name='checklist'),
    path('revisoes/<int:pk>/concluir/',activity_views.resolve_replan,name='resolve_replan'),
    path('aulas/<int:pk>/acompanhar/',learning_views.reflect,name='reflect_class'),
    path('aprendizagem/revisoes/<int:pk>/',learning_views.review,name='learning_review'),
    path('eventos/<int:pk>/iniciar/',learning_views.start,name='start_activity'),
    path('eventos/<int:pk>/conhecimento/',learning_views.awareness,name='awareness'),
    path("eventos/<int:pk>/excluir/", delete_record, {"model": Event, "return_name": "calendar_app:index"}, name="event_delete"),
]
