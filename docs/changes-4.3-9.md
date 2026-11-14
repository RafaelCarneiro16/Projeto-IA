# Arquivos das Etapas 4.3–9

## Infraestrutura e estilos

- Modificados: `package.json`, `package-lock.json`, `.gitignore`,
  `assets/css/app.css`, `assets/css/tokens.css`, `assets/css/base.css`,
  `assets/css/components.css`, `config/settings/base.py`, `config/test_runner.py`.
- Criados: `scripts/build-vendor.mjs`, `config/settings/testing.py`,
  `static/js/theme-init.js`, `static/js/app.js`, `static/js/assistant.js`,
  `static/js/calendar.js`, `static/js/guest-records.js`.
- Gerados/ignorados: `static/css/app.css`, `static/vendor/`, `staticfiles/`,
  nomes dos bancos temporários em `.cache/isolated-test-name.txt`.

## Backend

- Criados em `apps/core/`: `models.py`, `forms.py`, `crud.py`, `context_processors.py`.
- Modificado: `apps/core/views.py`.
- Criados em cada um de `academics`, `calendar_app`, `study_plans`: `models.py`,
  `forms.py`, `views.py`, `migrations/__init__.py`, `migrations/0001_initial.py`.
- Modificados: os `urls.py` desses três apps; `apps/accounts/forms.py`,
  `apps/accounts/views.py`, `apps/accounts/urls.py`.
- Preservados: usuário/perfil existentes, migração de accounts, arquitetura de
  seis apps, parser de conexão Neon, proteção de chat e notas antigas do navegador.

## Templates

- Modificados: `layouts/base.html`, `core/index.html`, `accounts/login.html`,
  `accounts/signup.html`, `accounts/profile.html`, `assistant/index.html`,
  `components/local_draft.html`.
- Criados em `components/`: `icon.html`, `icons.html`, `sidebar.html`, `navbar.html`,
  `messages.html`, `form_fields.html`, `empty_state.html`, `page_heading.html`,
  `theme_choices.html`, `guest_records.html`.
- Criados: `core/model_form.html`, `core/confirm_delete.html`,
  `accounts/settings.html`, `accounts/password_change.html`, `academics/index.html`,
  `calendar/index.html`, `study_plans/index.html`, `403.html`, `404.html`, `500.html`.

## Testes e documentação

- Criados: `tests/test_organization.py`, `tests/test_ui.py`, `tests/theme.test.cjs`,
  `tests/calendar.test.cjs`.
- Modificados: `tests/test_access.py`, `tests/test_database_config.py`.
- Documentação: `README.md`, `docs/tailwind.md`, `docs/access-policy.md`,
  `docs/neon.md`, `docs/architecture.md`, `docs/IMPLEMENTATION_STATUS.md` e este arquivo.

Nenhuma credencial ou arquivo `.env` foi modificado nesta execução. Nenhum
arquivo de usuário foi excluído; componentes antigos sem uso foram preservados.
Não houve commits, pushes, deploys ou convites a outros desenvolvedores.
