import tempfile
import uuid
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.assistant.finance import financial_snapshot
from apps.assistant.models import AgentAudit, Conversation, CreditPurchase, Document, DocumentChunk, Interaction, LLMCall, Message, PlanProposal
from apps.calendar_app.models import Event


@override_settings(AGENT_PROVIDER='local', AGENT_EXTERNAL_CALLS_ENABLED=False)
class ChatDeletionTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('chat-owner', 'owner@example.com')
        self.client.force_login(self.user)
        self.chat = Conversation.objects.create(user=self.user, title='Minha lista', context={'objective': 'Conteudo privado'})
        self.message = Message.objects.create(conversation=self.chat, role='user', text='Mensagem privada', payload={'facts': 'privado'}, request_key=uuid.uuid4())
        self.interaction = Interaction.objects.create(message=self.message, status='succeeded')
        self.url = reverse('assistant:delete_conversation', args=[self.chat.pk])

    def test_delete_removes_content_files_and_proposals_but_preserves_usage_and_calendar(self):
        with tempfile.TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            document = Document.objects.create(conversation=self.chat, name='lista.pdf', sha256='a' * 64, file=SimpleUploadedFile('lista.pdf', b'%PDF-test'), status='ready')
            self.message.documents.add(document)
            DocumentChunk.objects.create(document=document, page=1, text='Conteudo privado', fingerprint='x')
            storage, name = document.file.storage, document.file.name
            now = timezone.now()
            event = Event.objects.create(user=self.user, title='Sessao confirmada', start=now, end=now + timedelta(hours=1))
            proposal = PlanProposal.objects.create(conversation=self.chat, objective='Objetivo privado', data={'topics': ['Privado']}, status='confirmed')
            proposal.events.add(event)
            CreditPurchase.objects.create(amount_usd=5, reference='deletion-test')
            call = LLMCall.objects.create(interaction=self.interaction, provider='openai', model='test-model', component='generation', status='succeeded', reserved_tokens=100, input_tokens=80, output_tokens=20, reserved_usd=Decimal('.01'), cost_usd=Decimal('.01'))
            before = financial_snapshot()
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(self.url, {'confirm': 'yes'})
            self.assertEqual(response.status_code, 200)
            self.chat.refresh_from_db(); self.message.refresh_from_db()
            self.assertIsNotNone(self.chat.deleted_at)
            self.assertEqual(self.chat.context, {})
            self.assertEqual(self.chat.title, 'Conversa excluída')
            self.assertEqual(self.message.text, '')
            self.assertEqual(self.message.payload, {})
            self.assertFalse(Document.objects.filter(pk=document.pk).exists())
            self.assertFalse(DocumentChunk.objects.filter(document_id=document.pk).exists())
            self.assertFalse(storage.exists(name))
            self.assertFalse(PlanProposal.objects.filter(pk=proposal.pk).exists())
            self.assertTrue(Event.objects.filter(pk=event.pk).exists())
            self.assertTrue(LLMCall.objects.filter(pk=call.pk).exists())
            self.assertEqual(financial_snapshot()['committed'], before['committed'])
            self.assertEqual(financial_snapshot()['tokens'], before['tokens'])
            self.assertTrue(AgentAudit.objects.filter(actor=self.user, action='conversation.delete').exists())
            self.assertEqual(self.client.get(reverse('assistant:document', args=[document.pk])).status_code, 404)

    def test_deleted_conversation_cannot_be_listed_read_or_resumed(self):
        self.assertEqual(self.client.post(self.url, {'confirm': 'yes'}).status_code, 200)
        self.assertEqual(self.client.get(reverse('assistant:conversations')).json()['conversations'], [])
        self.assertEqual(self.client.get(reverse('assistant:history', args=[self.chat.pk])).status_code, 404)
        for extra in [{'conversation_id': str(self.chat.pk)}, {}]:
            data = {'message': 'Olá!', 'request_key': str(self.message.request_key), **extra}
            self.assertEqual(self.client.post(reverse('assistant:start_conversation'), data).status_code, 404)
        self.assertEqual(Conversation.objects.count(), 1)

    def test_only_owner_can_delete_even_if_other_account_is_superuser(self):
        other = get_user_model().objects.create_superuser('other', 'other@example.com', 'test-password')
        self.client.force_login(other)
        self.assertEqual(self.client.post(self.url, {'confirm': 'yes'}).status_code, 404)
        self.message.refresh_from_db()
        self.assertEqual(self.message.text, 'Mensagem privada')

    def test_login_post_confirmation_and_csrf_are_required(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertEqual(self.client.post(self.url).status_code, 400)
        strict = Client(enforce_csrf_checks=True); strict.force_login(self.user)
        self.assertEqual(strict.post(self.url, {'confirm': 'yes'}).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.post(self.url, {'confirm': 'yes'}).status_code, 302)

    def test_pending_processing_blocks_deletion_without_erasing_content(self):
        for state in ['queued', 'processing']:
            self.interaction.status = state; self.interaction.save()
            self.assertEqual(self.client.post(self.url, {'confirm': 'yes'}).status_code, 409)
            self.chat.refresh_from_db(); self.message.refresh_from_db()
            self.assertIsNone(self.chat.deleted_at)
            self.assertEqual(self.message.text, 'Mensagem privada')

    def test_repeated_delete_is_idempotent(self):
        for _ in range(2):
            self.assertEqual(self.client.post(self.url, {'confirm': 'yes'}).status_code, 200)
        self.assertEqual(AgentAudit.objects.filter(action='conversation.delete').count(), 1)

    def test_local_document_retry_blocks_deletion_until_finished(self):
        doc = Document.objects.create(conversation=self.chat, name='retry.pdf', file='unused.pdf', sha256='a'*64, status='queued', phase='retry_queued')
        self.assertEqual(self.client.post(self.url, {'confirm': 'yes'}).status_code, 409)
        doc.status = 'processing'; doc.save()
        self.assertEqual(self.client.post(self.url, {'confirm': 'yes'}).status_code, 409)
