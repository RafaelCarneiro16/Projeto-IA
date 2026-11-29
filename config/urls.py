from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("administracao/", include("apps.assistant.administration_urls")),
    path("contas/", include("apps.accounts.urls")),
    path("assistente/", include("apps.assistant.urls")),
    path("agenda/", include("apps.calendar_app.urls")),
    path("semestre/", include("apps.academics.urls")),
    path("planos/", include("apps.study_plans.urls")),
    path("planejador/", include("apps.planner.urls")),
    path("", include("apps.core.urls")),
]
