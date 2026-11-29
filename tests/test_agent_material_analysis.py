from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from apps.assistant.documents import material_context
from apps.assistant.models import AgentPolicy, Conversation, Document, DocumentChunk, Interaction, Message
from apps.assistant.orchestrator import run_interaction


@override_settings(AGENT_PROVIDER='openai', AGENT_EXTERNAL_CALLS_ENABLED=True, AGENT_PEDAGOGICAL_ANALYSIS_ENABLED=False, AGENT_HYBRID_DIALOGUE_ENABLED=False)
class MaterialAnalysisTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('reader', 'reader@example.com')
        self.conversation = Conversation.objects.create(user=self.user)
        self.document = Document.objects.create(
            conversation=self.conversation, name='lista.pdf', file='unused.pdf',
            sha256='a' * 64, status='ready', pages=2)
        for page, text in [(1, 'Questao 1: calcule a entropia.'), (2, 'Questao 2: aplique Bayes.')]:
            DocumentChunk.objects.create(document=self.document, page=page, text=text, fingerprint=str(page))
        policy = AgentPolicy.current()
        policy.input_tokens = 24000
        policy.context_chars = 20000
        policy.save()

    def ask(self, text):
        message = Message.objects.create(conversation=self.conversation, role='user', text=text)
        interaction = Interaction.objects.create(message=message)
        run_interaction(interaction.pk)
        interaction.refresh_from_db()
        return interaction, self.conversation.messages.filter(role='assistant').last()

    @patch('apps.assistant.orchestrator.complete', return_value={'text': 'Priorize probabilidade antes de Bayes (lista.pdf, página 2).'})
    def test_generic_followup_includes_both_pages_without_keyword_match(self, complete):
        interaction, response = self.ask('Quais conteúdos devo priorizar para estudar?')
        self.assertEqual(interaction.status, 'succeeded')
        context = complete.call_args.args[2]
        self.assertEqual([source['page'] for source in context['sources']], [1, 2])
        self.assertEqual(context['documents'][0]['coverage'], 'complete_extracted_text')
        self.assertFalse(complete.call_args.kwargs['allow_tools'])
        self.assertIn('Bayes', response.text)

    @patch('apps.assistant.orchestrator.complete', return_value={'text': 'A lista aborda entropia e probabilidade.'})
    def test_document_request_uses_generation_instead_of_raw_retrieval(self, complete):
        _, response = self.ask('Interprete a lista de exercícios enviada.')
        complete.assert_called_once()
        self.assertEqual(response.payload['kind'], 'message')

    def test_materials_from_other_conversations_are_excluded(self):
        other = Conversation.objects.create(user=self.user)
        hidden = Document.objects.create(conversation=other, name='privado.pdf', file='unused.pdf', sha256='b' * 64, status='ready')
        DocumentChunk.objects.create(document=hidden, page=1, text='Conteudo privado', fingerprint='hidden')
        sources, coverage = material_context(self.conversation)
        self.assertTrue(sources)
        self.assertEqual({s['document_id'] for s in sources}, {str(self.document.pk)})
        self.assertEqual(len(coverage), 1)

    @patch('apps.assistant.orchestrator.complete', return_value={'text': 'A cobertura do documento é parcial.'})
    def test_truncated_material_never_claims_complete_coverage(self, complete):
        DocumentChunk.objects.filter(document=self.document, page=2).update(text='Bayes ' * 6000)
        _, response = self.ask('Quais conteúdos devo estudar?')
        context = complete.call_args.args[2]
        self.assertEqual(context['documents'][0]['coverage'], 'partial')
        self.assertEqual([s['page'] for s in context['sources']], [1])

    @override_settings(AGENT_EXTERNAL_CALLS_ENABLED=False)
    @patch('apps.assistant.orchestrator.retrieve')
    @patch('apps.assistant.orchestrator.complete')
    def test_local_mode_keeps_sources_without_external_call(self, complete, retrieve):
        retrieve.return_value = [{'source': 'lista.pdf', 'page': 1, 'text': 'entropia'}]
        _, response = self.ask('Analise o material enviado.')
        complete.assert_not_called()
        self.assertEqual(response.payload['kind'], 'sources')
