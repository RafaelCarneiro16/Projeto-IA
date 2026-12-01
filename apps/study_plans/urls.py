from django.urls import path

from apps.core.crud import edit_record, delete_record
from . import views
from .forms import StudyPlanForm, StudyTaskForm
from .models import StudyPlan, StudyTask

app_name = "study_plans"
urlpatterns = [
    path('<int:pk>/',views.detail,name='detail'),
    path('<int:pk>/conhecimento/',views.awareness,name='awareness'),
    path("", views.index, name="index"),
    path("novo/", edit_record, {"model": StudyPlan, "form_class": StudyPlanForm, "title": "Novo plano de estudo", "return_name": "study_plans:index"}, name="plan_create"),
    path("<int:pk>/editar/", edit_record, {"model": StudyPlan, "form_class": StudyPlanForm, "title": "Editar plano", "return_name": "study_plans:index"}, name="plan_edit"),
    path("<int:pk>/excluir/", delete_record, {"model": StudyPlan, "return_name": "study_plans:index", "warning": "O plano, suas atividades e os blocos vinculados na agenda serão excluídos permanentemente."}, name="plan_delete"),
    path("atividades/nova/", edit_record, {"model": StudyTask, "form_class": StudyTaskForm, "title": "Nova atividade", "return_name": "study_plans:index"}, name="task_create"),
    path("atividades/<int:pk>/editar/", edit_record, {"model": StudyTask, "form_class": StudyTaskForm, "title": "Editar atividade", "return_name": "study_plans:index"}, name="task_edit"),
    path("atividades/<int:pk>/excluir/", delete_record, {"model": StudyTask, "return_name": "study_plans:index", "warning": "A atividade e seu bloco na agenda, se houver, serão excluídos."}, name="task_delete"),
    path("atividades/<int:pk>/alternar/", views.toggle_task, name="task_toggle"),
]
