from django.urls import path

from . import views
from .dashboard import dashboard

app_name = "assistant"
urlpatterns = [
    path("gestao/", dashboard, name="dashboard"),
    path("", views.index, name="index"),
    path("conversas/", views.start_conversation, name="start_conversation"),
    path("historico/", views.conversations, name="conversations"),
    path("historico/<uuid:conversation_id>/", views.history, name="history"),
    path("documentos/<uuid:document_id>/", views.download, name="document"),
    path("propostas/<uuid:proposal_id>/<str:action>/", views.proposal_action, name="proposal_action"),
]
