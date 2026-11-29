from django.urls import path
from . import administration as views

app_name = 'administration'
urlpatterns = [
    path('', views.overview, name='overview'),
    path('provedor/reabilitar/', views.reenable_provider, name='reenable_provider'),
    path('documentos/<uuid:document_id>/reprocessar/', views.retry_document, name='retry_document'),
    path('usuarios/<int:user_id>/', views.user_detail, name='user'),
    path('interacoes/<uuid:interaction_id>/', views.interaction_detail, name='interaction'),
    path('configurar/<str:kind>/', views.configuration, name='configuration'),
    path('ciencia/<str:kind>/novo/', views.science_edit, name='science_add'),
    path('ciencia/<str:kind>/<int:object_id>/', views.science_edit, name='science_edit'),
    path('artigos/<int:object_id>/arquivo/', views.article_file, name='article_file'),
    path('<str:module>/', views.overview, name='module'),
]
