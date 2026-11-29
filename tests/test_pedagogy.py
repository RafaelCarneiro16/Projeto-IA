import copy
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.assistant.models import AgentPolicy, Conversation, Document, DocumentChunk, Interaction, MaterialInterpretation, Message
from apps.assistant.orchestrator import run_interaction, text_facts
from apps.assistant.pedagogy import anchor_response, interpret_document, interpret_materials, planning_topics, validate_interpretation
from apps.planner.models import AvailabilityWindow
from apps.calendar_app.models import Event


def interpretation():
    quote = 'Determine a menor distância entre os vértices A e B.'
    base = {'discipline': 'Matemática', 'description': 'Representar conexões e custos para decidir o percurso mínimo.', 'subtopics': ['Vértices', 'Arestas'], 'skills': ['Modelar conexões'], 'methods': [], 'aliases': [], 'questions': ['1'], 'required': True, 'difficulty': 2, 'nature': 'inferred', 'uncertainty': 'medium', 'evidence': [{'page': 1, 'quote': quote}]}
    return {'summary': 'Problema de percurso mínimo.', 'concepts': [dict(base, name='Grafos', prerequisites=[]), dict(base, name='Caminhos mínimos', prerequisites=['Grafos'], methods=['Dijkstra quando os pesos são não negativos'])], 'questions': [{'number': '1', 'page': 1, 'quote': quote, 'objective': 'Encontrar o menor custo de percurso.', 'concepts': ['Grafos', 'Caminhos mínimos'], 'skills': ['Comparar percursos'], 'complexity': 3}], 'gaps': ['Confirmar se todos os pesos são não negativos.'], 'warnings': []}


def wire_output():
    result = interpretation()
    for concept in result['concepts']: concept['evidence'] = [{'source_id': 0}]
    for question in result['questions']:
        question.pop('page'); question.pop('quote'); question['source_id'] = 0
    return result


@override_settings(AGENT_PROVIDER='openai', AGENT_EXTERNAL_CALLS_ENABLED=True, AGENT_HYBRID_DIALOGUE_ENABLED=False)
class PedagogyTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('learner', 'learner@example.com')
        self.chat = Conversation.objects.create(user=self.user)
        self.doc = Document.objects.create(conversation=self.chat, name='percursos.pdf', file='unused.pdf', sha256='a'*64, status='ready', pages=1)
        self.chunk = DocumentChunk.objects.create(document=self.doc, page=1, text='1. Determine a menor distância entre os vértices A e B.', fingerprint='first')
        self.message = Message.objects.create(conversation=self.chat, role='user', text='Interprete a lista de exercícios.')
        self.interaction = Interaction.objects.create(message=self.message)
        policy = AgentPolicy.current(); policy.input_tokens = 24000; policy.context_chars = 20000; policy.save()

    @patch('apps.assistant.pedagogy.complete', side_effect=lambda *a, **k: wire_output())
    def test_implicit_concepts_cache_and_invalidation(self, complete):
        first = interpret_document(self.interaction, self.doc)
        second = interpret_document(self.interaction, self.doc)
        self.assertEqual(first.pk, second.pk); complete.assert_called_once()
        self.chunk.text += ' Atualização do enunciado.'; self.chunk.save()
        interpret_document(self.interaction, self.doc)
        self.assertEqual(complete.call_count, 2)

    @patch('apps.assistant.pedagogy.complete', side_effect=lambda *a, **k: wire_output())
    def test_graph_feeds_planning_without_manual_topic_input(self, complete):
        for day in range(7): AvailabilityWindow.objects.create(user=self.user, weekday=day, start_time='09:00', end_time='18:00')
        date = (timezone.localdate()+timedelta(days=7)).isoformat()
        self.message.text = f'Tenho uma prova para {date}. Organize meus estudos com esta lista.'; self.message.save()
        run_interaction(self.interaction.pk)
        self.interaction.refresh_from_db()
        self.assertEqual(self.interaction.status, 'succeeded')
        response = self.chat.messages.filter(role='assistant').last().payload
        self.assertEqual(response['kind'], 'proposal')
        self.assertEqual({t['name'] for t in response['proposal']['topics']}, {'Grafos', 'Caminhos mínimos'})
        self.assertIn('material_knowledge', response['proposal'])
        self.assertFalse(Event.objects.exists())

    def test_invented_citations_and_dangling_prerequisites_are_rejected(self):
        data = interpretation(); data['concepts'][0]['evidence'][0]['quote'] = 'Trecho inexistente.'
        with self.assertRaises(ValidationError): validate_interpretation(data, [{'page': 1, 'text': self.chunk.text}])
        data = interpretation(); data['concepts'][0]['prerequisites'] = ['Inventado']
        with self.assertRaises(ValidationError): validate_interpretation(data, [{'page': 1, 'text': self.chunk.text}])

    @patch('apps.assistant.pedagogy.complete', side_effect=lambda *a, **k: wire_output())
    def test_joint_materials_group_same_concepts_and_keep_sources(self, complete):
        other = Document.objects.create(conversation=self.chat, name='slides.pdf', file='unused2.pdf', sha256='b'*64, status='ready', pages=1)
        DocumentChunk.objects.create(document=other, page=1, text=self.chunk.text, fingerprint='second')
        knowledge = interpret_materials(self.interaction, self.chat)
        self.assertEqual(len(knowledge['concepts']), 2)
        self.assertEqual(len(knowledge['concepts'][0]['sources']), 2)
        self.assertEqual(len(knowledge['questions']), 2)
        topics = planning_topics(knowledge)
        self.assertEqual(topics[1]['prerequisites'], ['Grafos'])

    @patch('apps.assistant.pedagogy.complete', side_effect=lambda *a, **k: wire_output())
    def test_private_cache_is_not_reused_across_users(self, complete):
        interpret_document(self.interaction, self.doc)
        other = get_user_model().objects.create_user('other', 'other@example.com')
        chat = Conversation.objects.create(user=other)
        doc = Document.objects.create(conversation=chat, name=self.doc.name, file='x.pdf', sha256=self.doc.sha256, status='ready', pages=1)
        DocumentChunk.objects.create(document=doc, page=1, text=self.chunk.text, fingerprint='x')
        other_interaction = Interaction.objects.create(message=Message.objects.create(conversation=chat, role='user', text='Interpretar material'))
        interpret_document(other_interaction, doc)
        self.assertEqual(complete.call_count, 2)

    def test_relative_exam_weekday_is_resolved_locally(self):
        facts = text_facts('Tenho uma prova na quarta-feira. Organize meus estudos.')
        self.assertEqual(__import__('datetime').date.fromisoformat(facts['deadline']).weekday(), 2)

    def test_backend_recovers_literal_sources_and_closes_named_prerequisites(self):
        wire = wire_output(); wire['concepts'][0]['prerequisites'] = ['Conjuntos']
        data = anchor_response(wire, [{'id': 0, 'page': 1, 'text': self.chunk.text}])
        validate_interpretation(data, [{'page': 1, 'text': self.chunk.text}])
        prerequisite = next(c for c in data['concepts'] if c['name'] == 'Conjuntos')
        self.assertEqual(prerequisite['uncertainty'], 'high')
        self.assertEqual(prerequisite['nature'], 'inferred')
        self.assertEqual(data['concepts'][0]['evidence'][0]['quote'], self.chunk.text)
        wire['concepts'][0]['evidence'] = [{'source_id': 999}]
        with self.assertRaises(ValidationError): anchor_response(wire, [{'id': 0, 'page': 1, 'text': self.chunk.text}])

    @patch('apps.assistant.pedagogy.complete', side_effect=lambda *a, **k: wire_output())
    def test_explicit_topics_and_self_assessment_survive_followup(self, complete):
        self.message.payload = {'facts': {'topics': [{'name': 'Grafos', 'difficulty': 5, 'prior': 4}]}}
        self.message.save()
        run_interaction(self.interaction.pk)
        followup = Interaction.objects.create(message=Message.objects.create(conversation=self.chat, role='user', text='Quais conteúdos devo priorizar para estudar?'))
        run_interaction(followup.pk)
        self.chat.refresh_from_db()
        self.assertEqual(len(self.chat.context['topics']), 1)
        self.assertEqual(self.chat.context['topics'][0]['difficulty'], 5)
        self.assertEqual(self.chat.context['topics'][0]['prior'], 4)
