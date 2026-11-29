from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views
from . import profile_views
from . import questionnaire_views
from apps.calendar_app import routine_views

app_name = "accounts"
urlpatterns = [
    path("cadastro/", views.signup, name="signup"),
    path("login/", views.AccountLoginView.as_view(), name="login"),
    path("sair/", LogoutView.as_view(), name="logout"),
    path("perfil/", profile_views.section, name="profile"),
    path("perfil/configuracao/", profile_views.setup_visibility, name="setup_visibility"),
    path("perfil/avaliacao/<slug:kind>/salvar/",questionnaire_views.autosave,name='question_autosave'),
    path("perfil/avaliacao/<slug:kind>/refazer/",questionnaire_views.retake,name='question_retake'),
    path("perfil/rotina/", routine_views.routine, name="routine"),
    path("perfil/rotina/nova/", routine_views.routine_edit, name="routine_create"),
    path("perfil/rotina/<int:pk>/editar/", routine_views.routine_edit, name="routine_edit"),
    path("perfil/rotina/<int:pk>/excluir/", routine_views.routine_delete, name="routine_delete"),
    path("perfil/rotina/eleva/", routine_views.routine_assistant, name="routine_assistant"),
    path("perfil/<slug:section>/", profile_views.section, name="profile_section"),
    path("configuracoes/", views.settings, name="settings"),
    path("senha/", views.AccountPasswordChangeView.as_view(), name="password_change"),
]
