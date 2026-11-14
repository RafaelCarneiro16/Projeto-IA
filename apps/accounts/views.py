from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.db import IntegrityError, transaction
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from django.views.decorators.debug import sensitive_post_parameters

from .forms import SignUpForm, ProfileForm, PreferencesForm
from .models import StudentProfile
from .services import register_student


class AccountLoginView(LoginView):
    template_name = "accounts/login.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        profile = StudentProfile.objects.filter(user=self.request.user).first()
        self.request.session["account_theme"] = profile.theme if profile else "system"
        return response


@never_cache
@sensitive_post_parameters("password1", "password2")
@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")
    form = SignUpForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            user = register_student(form)
        except IntegrityError:
            # Database constraints also protect against concurrent registrations.
            form.add_error(None, "Não foi possível criar a conta com estes dados. Confira o usuário e o e-mail.")
        else:
            login(request, user)
            return redirect("assistant:index")
    return render(request, "accounts/signup.html", {"form": form})


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def profile(request):
    # Ownership comes exclusively from the authenticated session, never URL/POST IDs.
    form = ProfileForm(request.POST if request.method == "POST" else None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error("email", "Não foi possível usar este e-mail.")
        else:
            messages.success(request, "Perfil atualizado com sucesso.")
            return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"student": request.user, "form": form})


@never_cache
@require_http_methods(["GET", "POST"])
def settings(request):
    form = None
    saved_theme = None
    if request.user.is_authenticated:
        # Existing admin/script-created accounts may not have a profile yet.
        profile = StudentProfile.objects.filter(user=request.user).first() or StudentProfile(user=request.user)
        form = PreferencesForm(request.POST if request.method == "POST" else None, instance=profile)
        if request.method == "POST" and form.is_valid():
            form.save()
            saved_theme = form.cleaned_data["theme"]
            request.session["account_theme"] = saved_theme
            messages.success(request, "Preferências salvas na sua conta e neste navegador.")
    elif request.method == "POST":
        from django.contrib.auth.views import redirect_to_login
        return redirect_to_login(request.get_full_path())
    return render(request, "accounts/settings.html", {"form": form, "saved_theme": saved_theme})


class AccountPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:settings")

    def form_valid(self, form):
        messages.success(self.request, "Senha alterada. Sua sessão permanece ativa.")
        return super().form_valid(form)
