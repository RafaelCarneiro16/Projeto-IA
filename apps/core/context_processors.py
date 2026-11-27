from django.urls import reverse
from .themes import theme_registry


def navigation(request):
    match = request.resolver_match
    section = match.namespace if match else "core"
    items = [
        ("assistant", "Assistente IA", "sparkles"),
        ("calendar_app", "Minha Agenda", "calendar"),
        ("academics", "Meu Semestre", "book"),
        ("study_plans", "Planos de Estudo", "target"),
    ]
    title = next((label for namespace, label, icon in items if namespace == section), "ELEVA")
    if section == "accounts":
        title = {"profile": "Meu perfil", "settings": "Configurações", "password_change": "Alterar senha", "login": "Entrar", "signup": "Criar conta"}.get(match.url_name, "Minha conta")
    if section == "planner":
        title = {"style": "Meu ritmo de estudo"}.get(match.url_name, "Minha rotina")
    return {
        "navigation_items": [
            {"label": label, "icon": icon, "url": reverse(f"{namespace}:index"), "active": namespace == section}
            for namespace, label, icon in items
        ],
        "current_page_title": title,
        "appearance_themes": theme_registry(),
    }
