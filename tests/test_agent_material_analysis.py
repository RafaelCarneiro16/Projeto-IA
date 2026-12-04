from unittest.mock import patch
from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from apps.assistant.documents import material_context
from apps.assistant.models import AgentPolicy, Conversation, Document, DocumentChunk, Interaction, MaterialInterpretation, Message
from apps.assistant.orchestrator import run_interaction
from apps.assistant.providers import ProviderUnavailable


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

    @patch('apps.assistant.orchestrator.semantic_answer')
    @patch('apps.assistant.orchestrator.complete')
    def test_study_recommendation_uses_saved_questionnaire_without_model(self, complete, hybrid):
        from apps.assistant.study_recommendation import PROMPT
        from apps.planner.models import StudyStyleAnswer

        _, general = self.ask(PROMPT)
        self.assertIn('Ainda não há respostas suficientes', general.text)

        StudyStyleAnswer.objects.create(user=self.user, question_key='Q02', value='raramente')
        StudyStyleAnswer.objects.create(user=self.user, question_key='Q03', value='so_prova')
        interaction, personalized = self.ask(PROMPT)

        self.assertEqual(interaction.status, 'succeeded')
        self.assertEqual(personalized.payload['kind'], 'study_recommendation')
        self.assertIn('Autoteste', personalized.text)
        self.assertIn('Revisão espaçada', personalized.text)
        self.assertIn('DOI:', personalized.text)
        complete.assert_not_called()
        hybrid.assert_not_called()

    def ask(self, text, payload=None):
        message = Message.objects.create(conversation=self.conversation, role='user', text=text, payload=payload or {})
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

    @override_settings(AGENT_PEDAGOGICAL_ANALYSIS_ENABLED=True, AGENT_HYBRID_DIALOGUE_ENABLED=True)
    @patch('apps.assistant.pedagogy.describe', return_value='Conceitos do material')
    @patch('apps.assistant.pedagogy.interpret_materials', return_value={'concepts': [{'name': 'Entropia'}]})
    @patch('apps.assistant.orchestrator.semantic_answer')
    def test_explicit_material_topics_skip_hybrid_understanding(self, semantic_answer, interpret, describe):
        for question in ('Quais são os tópicos candidatos do material?',
                         'Quais são os pré-requisitos para resolver os exercícios deste PDF?',
                         'Quais tópicos deste material são essenciais e quais são complementares?'):
            with self.subTest(question=question):
                interaction, response = self.ask(question)
                self.assertEqual(interaction.status, 'succeeded')
                self.assertEqual(response.payload['knowledge']['concepts'], [{'name': 'Entropia'}])
        semantic_answer.assert_not_called()
        self.assertEqual(interpret.call_count, 3)

    @override_settings(AGENT_HYBRID_DIALOGUE_ENABLED=True)
    @patch('apps.assistant.orchestrator.semantic_answer')
    def test_explicit_lesson_is_previewed_before_calendar_creation(self, hybrid):
        from apps.assistant.calendar_actions import resolve
        from apps.calendar_app.models import Event
        from django.utils import timezone
        from datetime import timedelta

        interaction, response = self.ask('Adicione uma aula de Inteligência Artificial amanhã, das 14h às 16h.')

        self.assertEqual(interaction.status, 'succeeded')
        preview = response.payload['calendar_proposal']
        self.assertFalse(Event.objects.exists())
        resolve(self.user, preview['id'], preview['version'], 'confirm', self.conversation.pk)
        event = Event.objects.get()
        self.assertEqual((event.title, event.category), ('Inteligência Artificial', 'class'))
        start, end = timezone.localtime(event.start), timezone.localtime(event.end)
        self.assertEqual(start.date(), timezone.localdate() + timedelta(days=1))
        self.assertEqual((start.hour, end.hour), (14, 16))
        hybrid.assert_not_called()

    @override_settings(AGENT_HYBRID_DIALOGUE_ENABLED=True)
    @patch('apps.assistant.orchestrator.semantic_answer', side_effect=ProviderUnavailable('Contexto excedido', code='context_limit'))
    def test_replanning_asks_for_objective_without_an_active_plan(self, hybrid):
        interaction, response = self.ask('Não consegui estudar ontem. Como posso reorganizar o restante da semana?')

        self.assertEqual(interaction.status, 'succeeded')
        self.assertEqual(interaction.intent, 'replan')
        self.assertIn('Qual plano ou objetivo', response.text)

        followup, response = self.ask('Estudar para prova de IA, prazo 08/12')
        self.assertEqual(followup.status, 'succeeded')
        self.assertEqual(followup.intent, 'planning')
        self.assertEqual(response.payload['facts']['objective'], 'Estudar para prova de IA')
        self.assertTrue(response.payload['facts']['deadline'].endswith('-12-08'))

    @override_settings(AGENT_HYBRID_DIALOGUE_ENABLED=True)
    @patch('apps.assistant.orchestrator.semantic_answer')
    def test_replans_missed_sessions_from_calendar_even_in_another_conversation(self, hybrid):
        from datetime import datetime, time, timedelta
        from django.utils import timezone
        from apps.assistant.calendar_actions import resolve
        from apps.calendar_app.models import Event
        from apps.planner.models import AvailabilityWindow
        from apps.study_plans.models import StudyPlan, StudyTask

        today = timezone.localdate()
        yesterday, tomorrow = today - timedelta(days=1), today + timedelta(days=1)
        plan = StudyPlan.objects.create(user=self.user, name='Prova de Redes', objective='Estudar Redes',
                                        start_date=yesterday, deadline=tomorrow)
        AvailabilityWindow.objects.create(user=self.user, weekday=tomorrow.weekday(), start_time=time(14), end_time=time(17))
        missed = []
        for title, hour, status in (('TCP', 13, 'missed'), ('UDP', 14, 'missed'), ('DNS', 15, 'done')):
            task = StudyTask.objects.create(user=self.user, plan=plan, title=title, due_date=yesterday)
            start = timezone.make_aware(datetime.combine(yesterday, time(hour)))
            event = Event.objects.create(user=self.user, title=title, category='study',
                                         start=start, end=start + timedelta(minutes=45), status=status, study_task=task)
            if status == 'missed':
                missed.append(event)

        interaction, response = self.ask('Atrasei o estudo de ontem, reorganize as sessões não concluídas.')
        self.assertEqual(interaction.status, 'succeeded')
        preview = response.payload['calendar_proposal']
        self.assertEqual([op['target_id'] for op in preview['operations']], [event.pk for event in missed])
        self.assertEqual(Event.objects.filter(status='missed').count(), 2)

        resolve(self.user, preview['id'], preview['version'], 'confirm', self.conversation.pk)
        for event in missed:
            event.refresh_from_db()
            self.assertEqual(event.status, 'planned')
            self.assertEqual(event.study_task.plan_id, plan.pk)
            self.assertEqual(event.study_task.due_date, tomorrow)
        self.assertEqual(Event.objects.get(title='DNS').status, 'done')
        self.assertLessEqual(missed[0].end, missed[1].start)
        hybrid.assert_not_called()

    @override_settings(AGENT_HYBRID_DIALOGUE_ENABLED=True)
    @patch('apps.assistant.orchestrator.semantic_answer', side_effect=ProviderUnavailable('Contexto excedido', code='context_limit'))
    def test_shortcuts_handle_missing_details_without_generic_error(self, hybrid):
        self.document.delete()
        for question, expected in (
            ('Quais são os pré-requisitos para resolver os exercícios deste PDF?', 'Anexe o PDF'),
            ('Quais tópicos deste material são essenciais e quais são complementares?', 'Anexe o PDF'),
            ('Quero revisar um conteúdo e praticar com exercícios. Você pode me ajudar?', 'Qual conteúdo'),
            ('Adicione uma aula de [disciplina] [hoje ou amanhã], das [início] às [término].', 'Preencha o nome'),
            ('Quero organizar meus estudos para uma prova. Por onde começo?', 'informe seu objetivo'),
        ):
            with self.subTest(question=question):
                interaction, response = self.ask(question)
                self.assertEqual(interaction.status, 'succeeded')
                self.assertIn(expected, response.text)
        hybrid.assert_called_once()

    @override_settings(AGENT_HYBRID_DIALOGUE_ENABLED=True)
    @patch('apps.assistant.orchestrator.semantic_answer', side_effect=ProviderUnavailable('Contexto excedido', code='context_limit'))
    @patch('apps.assistant.orchestrator.complete', return_value={'text': 'Revise a janela TCP e pratique com dois exercícios.'})
    def test_review_shortcut_and_topic_bypass_hybrid_context(self, complete, hybrid):
        self.document.delete()
        _, question = self.ask('Quero revisar um conteúdo e praticar com exercícios. Você pode me ajudar?',
                               {'proposal_ref': {'type': 'plan'}})
        self.assertIn('Qual conteúdo', question.text)
        complete.assert_not_called()

        interaction, reply = self.ask('Janela TCP')
        self.assertEqual(interaction.status, 'succeeded')
        self.assertIn('dois exercícios', reply.text)
        self.assertEqual(complete.call_args.args[2], {'subject': 'Janela TCP'})
        hybrid.assert_not_called()

    @override_settings(AGENT_HYBRID_DIALOGUE_ENABLED=True)
    @patch('apps.assistant.orchestrator.semantic_answer', side_effect=ProviderUnavailable('Contexto excedido', code='context_limit'))
    def test_planning_cards_continue_without_hybrid_call_after_the_initial_request(self, hybrid):
        from datetime import timedelta
        from django.utils import timezone
        from apps.assistant.conversation_flow import answer as validate_card_answer
        from apps.calendar_app.models import Event

        self.document.delete()
        deadline = (timezone.localdate() + timedelta(days=10)).isoformat()
        _, response = self.ask('Quero organizar meus estudos para uma prova. Por onde começo?')
        for field, value in (
            ('objective', 'Preparar para a prova de Redes'),
            ('deadline', deadline),
            ('availability', [{'weekday': day, 'start': '18:00', 'end': '20:00'} for day in range(7)]),
            ('topics', 'Camada de transporte, Controle de congestionamento'),
        ):
            with self.subTest(field=field):
                card = response.payload['interaction_card']
                self.assertEqual(card['field'], field)
                reference = {key: card[key] for key in ('id', 'version')}
                self.conversation.refresh_from_db()
                facts = validate_card_answer(self.conversation, reference, value)
                interaction, response = self.ask(
                    f"{card['prompt']}\nMinha resposta: {value}",
                    {'card_ref': reference, 'facts': facts},
                )
                self.assertEqual(interaction.status, 'succeeded')
        self.assertEqual(response.payload['kind'], 'proposal')
        self.assertEqual(response.payload['proposal']['facts']['deadline'], deadline)
        self.assertEqual([topic['name'] for topic in response.payload['proposal']['facts']['topics']],
                         ['Camada de transporte', 'Controle de congestionamento'])
        self.assertFalse(Event.objects.exists())
        hybrid.assert_called_once()

    @override_settings(AGENT_PEDAGOGICAL_ANALYSIS_ENABLED=True, AGENT_HYBRID_DIALOGUE_ENABLED=True)
    @patch('apps.assistant.orchestrator.timezone.localdate', return_value=date(2026, 11, 29))
    @patch('apps.assistant.pedagogy.planning_topics', return_value=[{'name': 'Entropia'}])
    @patch('apps.assistant.pedagogy.interpret_materials', return_value={'concepts': [{'name': 'Entropia'}]})
    @patch('apps.assistant.orchestrator.semantic_answer', side_effect=ProviderUnavailable('Contexto excedido', code='context_limit'))
    def test_pdf_study_deadline_survives_hybrid_context_limit(self, hybrid, interpret, topics, today):
        interaction, response = self.ask('quero estudar a materia desse pdf ate 06/12')

        self.assertEqual(interaction.status, 'succeeded')
        self.assertEqual(response.payload['facts']['deadline'], '2026-12-06')
        self.assertEqual(response.payload['knowledge']['concepts'], [{'name': 'Entropia'}])
        self.assertIn('availability', response.payload['missing'])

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
        retrieve.return_value = [{'source': 'lista.pdf', 'document_id': str(self.document.pk), 'page': 1, 'text': 'entropia'}]
        _, response = self.ask('Analise o material enviado.')
        complete.assert_not_called()
        self.assertEqual(response.payload['kind'], 'sources')
        self.assertNotIn('knowledge', response.payload)
        self.assertIn('Ainda não há conceitos interpretados', response.text)

    @override_settings(AGENT_EXTERNAL_CALLS_ENABLED=False)
    @patch('apps.assistant.orchestrator.retrieve', return_value=[])
    @patch('apps.assistant.pedagogy.complete')
    def test_local_mode_shows_cached_concepts_even_without_search_hits(self, complete, retrieve):
        from django.conf import settings
        from apps.assistant.pedagogy import ENGINE_VERSION, fingerprint

        model = AgentPolicy.current().selected_model or settings.AGENT_MODEL
        chunks = list(self.document.chunks.order_by('page', 'pk').values('page', 'text'))
        MaterialInterpretation.objects.create(
            document=self.document, model=model, engine_version=ENGINE_VERSION,
            fingerprint=fingerprint(self.document, model, chunks),
            coverage={'complete': True, 'text_complete': True},
            data={'concepts': [{'name': 'Probabilidade', 'required': False, 'aliases': [], 'prerequisites': [],
                                'evidence': [{'page': 2, 'quote': chunks[1]['text']}]},
                               {'name': 'Entropia', 'required': True, 'aliases': [], 'prerequisites': [],
                                'evidence': [{'page': 1, 'quote': chunks[0]['text']}]}],
                  'questions': [], 'warnings': [], 'gaps': []},
        )

        _, response = self.ask('Analise o material enviado.')

        complete.assert_not_called()
        self.assertEqual([item['name'] for item in response.payload['knowledge']['concepts']], ['Entropia', 'Probabilidade'])
