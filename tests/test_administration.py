from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command, CommandError
from django.test import TestCase, TransactionTestCase, Client, override_settings
from django.urls import reverse

from apps.assistant.access import administrator_group, set_access
from apps.assistant.models import AgentAudit, AgentPolicy, Conversation, Document, Interaction, LLMCall, Message, ScientificArticle, ScientificEvidence, UserQuota
from apps.assistant.providers import ensure_external_enabled, ProviderUnavailable


class AdministrationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.root = User.objects.create_superuser('root-test', 'root@example.com', 'local-test-only')
        self.admin = User.objects.create_user('admin-test', 'admin@example.com', 'local-test-only', is_staff=True)
        self.admin.groups.add(administrator_group())
        self.student = User.objects.create_user('student-test', 'student@example.com', 'local-test-only')
        self.overview = reverse('administration:overview')

    def test_admin_modules_render_without_private_content(self):
        chat = Conversation.objects.create(user=self.student, title='PRIVATE_TITLE')
        row = Interaction.objects.create(message=Message.objects.create(conversation=chat, role='user', text='PRIVATE_MESSAGE'), status='succeeded')
        self.client.force_login(self.admin)
        for module in ['overview', 'users', 'tokens', 'interactions', 'finance', 'science', 'settings', 'documents', 'audit']:
            response = self.client.get(self.overview if module == 'overview' else reverse('administration:module', args=[module]))
            self.assertEqual(response.status_code, 200, module)
            self.assertNotContains(response, 'PRIVATE_MESSAGE')
            self.assertNotContains(response, 'PRIVATE_TITLE')
        response = self.client.get(reverse('administration:interaction', args=[row.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'PRIVATE_MESSAGE')

    def test_normal_users_and_forged_posts_are_denied(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.overview).status_code, 403)
        self.assertEqual(self.client.post(reverse('administration:user', args=[self.student.pk]), {'action': 'role', 'role': 'superuser'}).status_code, 403)
        self.student.refresh_from_db(); self.assertFalse(self.student.is_superuser)

    def test_admin_cannot_grant_roles_or_edit_global_finance_even_with_model_permission(self):
        self.client.force_login(self.admin)
        self.admin.user_permissions.add(Permission.objects.get(codename='change_agentpolicy'))
        for role in ('admin', 'superuser', 'user'):
            self.assertEqual(self.client.post(reverse('administration:user', args=[self.student.pk]), {'action': 'role', 'role': role}).status_code, 403)
        for kind in ['policy', 'purchase', 'price']:
            self.assertEqual(self.client.post(reverse('administration:configuration', args=[kind]), {}).status_code, 403)
        self.assertEqual(self.client.post(reverse('admin:assistant_agentpolicy_change', args=[1]), {}).status_code, 403)

    def test_root_can_promote_and_revoke_all_grants(self):
        set_access(self.root, self.student, role='admin')
        self.student.refresh_from_db()
        self.assertTrue(self.student.is_staff)
        self.assertTrue(self.student.has_perm('assistant.manage_eleva_users'))
        set_access(self.root, self.student, role='user')
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_staff)
        self.assertFalse(self.student.groups.exists())
        self.assertTrue(AgentAudit.objects.filter(action__startswith='users.access').exists())

    def test_admin_can_manage_common_accounts_and_quota_but_not_other_admins(self):
        self.client.force_login(self.admin)
        url = reverse('administration:user', args=[self.student.pk])
        self.assertEqual(self.client.post(url, {'action': 'quota', 'daily_tokens': 123, 'monthly_tokens': 456}).status_code, 302)
        self.assertEqual(UserQuota.objects.get(user=self.student).daily_tokens, 123)
        self.assertEqual(self.client.post(url, {'action': 'activation', 'active': 'no'}).status_code, 302)
        self.student.refresh_from_db(); self.assertFalse(self.student.is_active)
        self.assertEqual(self.client.post(reverse('administration:user', args=[self.root.pk]), {'action': 'activation', 'active': 'no'}).status_code, 403)

    def test_last_superuser_is_preserved_in_service_and_model(self):
        for kwargs in [{'role': 'user'}, {'active': False}]:
            with self.assertRaises(ValidationError): set_access(self.root, self.root, **kwargs)
        self.root.is_active = False
        with self.assertRaises(ValidationError): self.root.save()
        self.root.refresh_from_db()
        with self.assertRaises(ValidationError): self.root.delete()

    def test_csrf_required_and_sidebar_link_is_permission_based(self):
        strict = Client(enforce_csrf_checks=True); strict.force_login(self.root)
        self.assertEqual(strict.post(reverse('administration:user', args=[self.student.pk]), {'action': 'role', 'role': 'admin'}).status_code, 403)
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get('/'), 'aria-label="Administração"')
        self.client.force_login(self.admin)
        self.assertContains(self.client.get('/'), 'aria-label="Administração"')

    def test_terminal_promotion_preserves_password_and_requires_confirmation(self):
        old = self.student.password
        with self.assertRaises(CommandError): call_command('eleva_promote_superuser', username=self.student.username)
        call_command('eleva_promote_superuser', username=self.student.username, confirm=True, verbosity=0)
        self.student.refresh_from_db()
        self.assertTrue(self.student.is_superuser); self.assertEqual(self.student.password, old)

    @override_settings(AGENT_EXTERNAL_CALLS_ENABLED=True, OPENAI_API_KEY='synthetic-test-only')
    def test_database_pause_blocks_paid_transport(self):
        policy = AgentPolicy.current(); policy.external_calls_allowed = False; policy.save()
        with self.assertRaises(ProviderUnavailable) as error: ensure_external_enabled()
        self.assertEqual(error.exception.code, 'administratively_paused')

    @override_settings(AGENT_SEMANTIC_ENABLED=False)
    def test_scientific_review_requires_current_source_version(self):
        article = ScientificArticle.objects.create(title='Software fixture', citation='Synthetic test only', file='unused.pdf', status='ready', extracted={'chunks': [{'page': 1, 'text': 'Literal evidence for software testing, not a real scientific claim.'}]})
        evidence = ScientificEvidence.objects.create(article=article, page=1, text='Literal evidence for software testing, not a real scientific claim.')
        self.client.force_login(self.admin)
        url = reverse('administration:science_edit', args=['evidence', evidence.pk])
        self.assertEqual(self.client.post(url, {'interpretation': 'Interpretação de teste', 'review_status': 'approved', 'source_version': 1}).status_code, 302)
        evidence.refresh_from_db(); self.assertTrue(evidence.approved)
        article.title = 'Changed fixture'; article.save()
        response = self.client.post(url, {'interpretation': 'Antiga', 'review_status': 'approved', 'source_version': 1})
        self.assertEqual(response.status_code, 200)
        evidence.refresh_from_db(); self.assertFalse(evidence.approved)

    def test_retry_is_local_and_reenable_is_superuser_only(self):
        chat = Conversation.objects.create(user=self.student)
        document = Document.objects.create(conversation=chat, name='PRIVATE_NAME', file='unused.pdf', sha256='a'*64, status='failed')
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('administration:retry_document', args=[document.pk])).status_code, 302)
        document.refresh_from_db(); self.assertEqual(document.phase, 'retry_queued')
        self.assertFalse(LLMCall.objects.exists())
        self.assertEqual(self.client.post(reverse('administration:reenable_provider'), {'confirm': 'yes'}).status_code, 403)


class AdministrativeConcurrencyTests(TransactionTestCase):
    def test_concurrent_revocations_cannot_remove_last_superuser(self):
        from concurrent.futures import ThreadPoolExecutor
        from django.db import close_old_connections
        User = get_user_model()
        users = [User.objects.create_superuser(f'root-{i}', f'root-{i}@example.com', 'synthetic-only') for i in range(2)]
        AgentPolicy.current()
        def revoke(user_id):
            close_old_connections()
            try:
                user = User.objects.get(pk=user_id)
                try:
                    set_access(user, user, role='user'); return 'changed'
                except ValidationError: return 'protected'
            finally: close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(revoke, [u.pk for u in users]))
        self.assertEqual(sorted(results), ['changed', 'protected'])
        self.assertEqual(User.objects.filter(is_active=True, is_superuser=True).count(), 1)
