from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("cadastro/", views.signup, name="signup"),
    path("login/", views.AccountLoginView.as_view(), name="login"),
    path("sair/", LogoutView.as_view(), name="logout"),
    path("perfil/", views.profile, name="profile"),
    path("configuracoes/", views.settings, name="settings"),
    path("senha/", views.AccountPasswordChangeView.as_view(), name="password_change"),
]
