from django.urls import path

from apps.core.crud import edit_record, delete_record
from apps.calendar_app.forms import AssessmentForm
from apps.calendar_app.models import Event
from . import views
from . import education
from .forms import SemesterForm, SubjectForm
from .models import Semester, Subject

app_name = "academics"
urlpatterns = [
    path('formacoes/nova/',education.edit,name='education_create'),
    path('formacoes/<int:pk>/editar/',education.edit,name='education_edit'),
    path("", views.index, name="index"),
    path("periodos/novo/", edit_record, {"model": Semester, "form_class": SemesterForm, "title": "Novo período letivo", "return_name": "academics:index"}, name="semester_create"),
    path("periodos/<int:pk>/editar/", edit_record, {"model": Semester, "form_class": SemesterForm, "title": "Editar período", "return_name": "academics:index"}, name="semester_edit"),
    path("periodos/<int:pk>/excluir/", delete_record, {"model": Semester, "return_name": "academics:index", "warning": "As disciplinas e seus blocos de aula gerados automaticamente também serão excluídos. Os demais eventos permanecem na agenda."}, name="semester_delete"),
    path("disciplinas/nova/", edit_record, {"model": Subject, "form_class": SubjectForm, "title": "Nova disciplina", "return_name": "academics:index"}, name="subject_create"),
    path("disciplinas/<int:pk>/editar/", edit_record, {"model": Subject, "form_class": SubjectForm, "title": "Editar disciplina", "return_name": "academics:index"}, name="subject_edit"),
    path("disciplinas/<int:pk>/excluir/", delete_record, {"model": Subject, "return_name": "academics:index", "warning": "Os blocos de aula gerados automaticamente serão excluídos. Os demais eventos permanecem na agenda."}, name="subject_delete"),
    path("avaliacoes/nova/", edit_record, {"model": Event, "form_class": AssessmentForm, "title": "Nova prova ou avaliação", "return_name": "academics:index", "initial": {"category": "exam"}}, name="assessment_create"),
]
