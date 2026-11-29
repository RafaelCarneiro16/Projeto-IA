from django.urls import path

from . import views
from .dashboard import dashboard

app_name = "assistant"
urlpatterns = [
    path('interacoes/<uuid:interaction_id>/apresentacao/',views.render_receipt,name='render_receipt'),
    path("gestao/", dashboard, name="dashboard"),
    path("", views.index, name="index"),
    path("conversas/", views.start_conversation, name="start_conversation"),
    path("historico/", views.conversations, name="conversations"),
    path("historico/<uuid:conversation_id>/", views.history, name="history"),
    path("conversas/<uuid:conversation_id>/excluir/", views.delete_conversation, name="delete_conversation"),
    path("documentos/<uuid:document_id>/", views.download, name="document"),
    path("propostas/<uuid:proposal_id>/<str:action>/", views.proposal_action, name="proposal_action"),
    path("agenda/propostas/<uuid:proposal_id>/<str:action>/", views.calendar_proposal_action, name="calendar_proposal_action"),
    path("interacoes/<uuid:interaction_id>/cancelar/", views.cancel_interaction, name="cancel_interaction"),
]
