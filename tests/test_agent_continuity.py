import io
import copy
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
import uuid
from datetime import datetime,time as clock,timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command,CommandError
from django.test import SimpleTestCase,TestCase,override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import StudentProfile
from apps.academics.models import Semester,Subject
from apps.calendar_app.models import Event
from apps.assistant import semantic
from apps.assistant.actions import confirm_proposal
from apps.assistant.documents import process_document,retrieve,extract_pdf
from apps.assistant.facts import suggest_facts
from apps.assistant.knowledge import analyze_chunks
from apps.assistant.models import (AgentPolicy,ArticleRevision,ComponentRun,Conversation,Document,DocumentChunk,
    Interaction,LLMCall,Message,ScientificArticle,ScientificEvidence)
from apps.assistant.orchestrator import plan_response,run_interaction,text_facts
from apps.assistant.planning import build_schedule,profile_facts,busy_times
from apps.planner.models import StudyStyleAnswer
from tests.agent_fixtures import text_pdf
from tests.test_agent import planning_facts


class NaturalLanguageTests(SimpleTestCase):
    def test_natural_objective_topics_date_and_multiple_days(self):
        deadline=(timezone.localdate()+timedelta(days=10)).isoformat()
        facts=text_facts(f'Quero aprender matematica e fisica ate {deadline}; posso segunda e quarta das 18h30 as 20h00.')
        self.assertIn('aprender',facts['objective'])
        self.assertEqual([t['name'] for t in facts['topics']],['matematica','fisica'])
        self.assertEqual(facts['deadline'],deadline)
        self.assertEqual([w['weekday'] for w in facts['availability']],[0,2])
        self.assertEqual(facts['availability'][0]['start'],'18:30:00')

    def test_relative_date_and_single_missing_field(self):
        self.assertEqual(text_facts('Prazo daqui a 10 dias')['deadline'],(timezone.localdate()+timedelta(days=10)).isoformat())
        self.assertEqual(text_facts('Limites, derivadas',{'_pending_fields':['topics']})['topics'][0]['name'],'Limites')

    def test_invalid_availability_is_rejected_instead_of_guessed(self):
        with self.assertRaises(ValidationError): text_facts('segunda das 22h as 18h')

    def test_structured_suggestions_ignore_nonexistent_source_spans(self):
        fake={'objective':'Aprender calculo','deadline':None,'topics':['calculo'],'availability':None,'source_spans':{'objective':'texto que nao existe','deadline':None,'topics':'calculo','availability':None}}
        with patch('apps.assistant.facts.complete',return_value=fake):
            result=suggest_facts(None,'Quero calculo')
        self.assertNotIn('objective',result)
        self.assertEqual(result['topics'][0]['name'],'calculo')

    def test_peak_shift_is_considered_without_leaving_availability(self):
        facts=planning_facts(); facts['preferred_shift']='evening'
        facts['availability']=[{'weekday':d,'start':'08:00','end':'10:00'} for d in range(7)]+[{'weekday':d,'start':'18:00','end':'20:00'} for d in range(7)]
        result=build_schedule(facts,[],daily_limit=60)
        self.assertTrue(result['sessions'])
        self.assertTrue(all(datetime.fromisoformat(s['start']).hour>=18 for s in result['sessions']))


@override_settings(AGENT_PROVIDER='local',AGENT_EXTERNAL_CALLS_ENABLED=False)
class ContinuityIntegrationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('continuity','continuity@example.com')
        self.conversation=Conversation.objects.create(user=self.user)
        StudentProfile.objects.create(user=self.user)
        self.media=tempfile.TemporaryDirectory(); self.addCleanup(self.media.cleanup)
        self.settings_context=override_settings(MEDIA_ROOT=self.media.name)
        self.settings_context.enable(); self.addCleanup(self.settings_context.disable)

    def document(self,data,name='synthetic.pdf'):
        import hashlib
        doc=Document(conversation=self.conversation,name=name,sha256=hashlib.sha256(data).hexdigest(),size_bytes=len(data))
        doc.file.save(name,SimpleUploadedFile(name,data,content_type='application/pdf')); return doc

    def test_semantic_retrieval_without_matching_keywords_and_private_isolation(self):
        if not semantic.available(): self.skipTest('Prepare local semantic model first.')
        first=self.document(text_pdf(['O automovel foi conduzido por uma estrada ate a garagem.']))
        process_document(first)
        other=get_user_model().objects.create_user('different','different@example.com')
        other_conversation=Conversation.objects.create(user=other)
        hidden=Document.objects.create(conversation=other_conversation,name='private',sha256='x'*64,file='x.pdf',status='ready')
        DocumentChunk.objects.create(document=hidden,page=1,text='Dirigir um carro na rodovia.',fingerprint='hidden',embedding=semantic.vectors(['Dirigir um carro na rodovia.'])[0],embedding_version=semantic.version())
        sources=retrieve(self.conversation,'Dirigir um carro na rodovia.')
        self.assertTrue(sources)
        self.assertEqual(sources[0]['retrieval'],'semantic_local')
        self.assertEqual(sources[0]['document_id'],str(first.pk))
        self.assertTrue(all(s.get('document_id')!=str(hidden.pk) for s in sources))
        self.assertFalse(LLMCall.objects.exists())

    def test_document_reuse_avoids_reparsing_same_user_material(self):
        data=text_pdf(['DOCUMENTO SINTETICO: estudo de calculo, derivadas e limites para teste local.'])
        first=self.document(data); process_document(first)
        self.conversation=Conversation.objects.create(user=self.user)
        second=self.document(data)
        with patch('apps.assistant.documents.extract_pdf',side_effect=AssertionError('Must use private cache')):
            process_document(second)
        second.refresh_from_db(); self.assertTrue(second.analysis['cache_reused'])
        self.assertEqual(second.phase,'complete'); self.assertEqual(second.progress,100)

    def test_semantic_failure_preserves_lexical_retrieval(self):
        doc=self.document(text_pdf(['Documento sintetico de calculo para testar disponibilidade.']))
        doc.status='ready'; doc.save()
        DocumentChunk.objects.create(document=doc,page=1,text='Documento sintetico de calculo para testar disponibilidade.',fingerprint='fallback')
        with patch('apps.assistant.semantic.query_vector',side_effect=ValueError('unavailable')):
            result=retrieve(self.conversation,'calculo')
        self.assertEqual(result[0]['retrieval'],'lexical')

    @unittest.skipUnless(os.name=='nt','Requires local Windows OCR')
    def test_real_ocr_recovers_scanned_synthetic_pdf(self):
        from PIL import Image,ImageDraw,ImageFont
        image=Image.new('RGB',(1500,1000),'white'); draw=ImageDraw.Draw(image)
        font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',45)
        draw.multiline_text((60,100),'MATERIAL SINTETICO DE TESTE\nPlanejamento e aprendizagem.\nEstudar e resolver exercicios.',font=font,fill='black',spacing=30)
        stream=io.BytesIO(); image.save(stream,'PDF'); image.close()
        document=self.document(stream.getvalue()); process_document(document); document.refresh_from_db()
        self.assertEqual(document.status,'ready',document.warning)
        self.assertEqual(document.analysis['ocr_recovered_pages'],[1])
        self.assertIn('Planejamento',document.chunks.first().text)
        self.assertTrue(document.analysis['memory_limit_active'])

    def test_semantic_groups_and_prerequisites_are_reviewable_candidates(self):
        doc=self.document(text_pdf(['Texto sintetico. Antes de estudar derivadas, revisar limites e funcoes. Este material e apenas um teste de infraestrutura.']))
        process_document(doc); doc.refresh_from_db()
        self.assertTrue(doc.analysis['topic_groups'])
        self.assertTrue(doc.analysis['possible_dependencies'])
        self.assertFalse(doc.analysis['scientific_validation'])
        self.assertIn('complexity_estimate',doc.analysis)

    def test_visual_material_is_reported_as_partial_not_fully_understood(self):
        doc=self.document(text_pdf(['MATERIAL SINTETICO: a tabela e o grafico representam variacao de valores em uma figura. Revisar os elementos visuais.']))
        process_document(doc); doc.refresh_from_db()
        self.assertEqual(doc.status,'partial')
        self.assertEqual(doc.analysis['visual_review_pages'],[1])
        self.assertIn('revisão visual',doc.warning)

    def test_article_candidates_approval_rejection_and_version_snapshot(self):
        article=ScientificArticle(title='SINTETICO - infraestrutura',citation='Material sintetico, nao e referencia cientifica',authors='Equipe de teste',year=2026,tags=['sintetico'])
        data=text_pdf(['Este estudo sintetico sobre aprendizagem serve exclusivamente para testar extracao, revisao humana e rastreabilidade de paginas.'])
        article.file.save('synthetic.pdf',SimpleUploadedFile('synthetic.pdf',data,content_type='application/pdf'))
        call_command('agent_worker',once=True,stdout=io.StringIO())
        article.refresh_from_db(); self.assertEqual(article.status,'ready')
        evidence=article.evidence.first(); self.assertIsNotNone(evidence); self.assertFalse(evidence.approved)
        self.assertEqual(retrieve(self.conversation,'aprendizagem'),[])
        evidence.approved=True; evidence.reviewed_by=self.user; evidence.reviewed_at=timezone.now(); evidence.save()
        self.assertTrue(retrieve(self.conversation,'aprendizagem'))
        evidence.approved=False; evidence.review_status='rejected'; evidence.save()
        self.assertEqual(retrieve(self.conversation,'aprendizagem'),[])
        old_citation=article.citation
        article.citation='SINTETICO - segunda versao'; article.save(); article.refresh_from_db()
        self.assertEqual(article.version,2)
        self.assertEqual(ArticleRevision.objects.get(article=article).metadata['citation'],old_citation)

    def test_import_manifest_does_not_require_code_or_approve_science(self):
        folder=Path(self.media.name); (folder/'test.pdf').write_bytes(text_pdf(['Material sintetico de estudo sem valor de evidencia cientifica real.']))
        manifest=folder/'articles.json'; manifest.write_text(json.dumps([{'file':'test.pdf','title':'SINTETICO','citation':'Fixture, nao artigo real','category':'Teste','tags':['fixture']}]))
        call_command('import_scientific_articles',str(manifest),stdout=io.StringIO())
        call_command('import_scientific_articles',str(manifest),stdout=io.StringIO())
        self.assertEqual(ScientificArticle.objects.get().category,'Teste')
        self.assertFalse(ScientificEvidence.objects.filter(approved=True).exists())

    def test_rule_updates_are_versioned_and_do_not_claim_scientific_validity(self):
        from apps.assistant.models import PlanningRule,RuleRevision
        rule=PlanningRule.objects.create(name='Heuristica provisoria',parameters={'break_minutes':5},justification='Teste experimental, sem evidencia institucional',active=True)
        rule.parameters={'break_minutes':10}; rule.save()
        self.assertEqual(rule.version,2)
        self.assertEqual(RuleRevision.objects.get(rule=rule).data['parameters'],{'break_minutes':5})

    def test_assessment_deadline_and_weight_are_attached_to_matching_topic(self):
        facts=planning_facts()
        self.conversation.context=facts; self.conversation.save()
        due=timezone.localdate()+timedelta(days=3)
        Event.objects.create(
            user=self.user, title='Limites', category=Event.Category.EXAM, weight=80,
            start=timezone.make_aware(datetime.combine(due,clock(9))),
            end=timezone.make_aware(datetime.combine(due,clock(10))),
        )

        updated,_=profile_facts(self.user,self.conversation)
        topic=next(item for item in updated['topics'] if item['name']=='Limites')
        self.assertEqual(topic['assessment_deadline'],due.isoformat())
        self.assertEqual(topic['assessment_weight'],80)
        self.assertNotIn('assessment_deadline',next(item for item in updated['topics'] if item['name']=='Derivadas'))

    def test_validated_base_rule_adapts_proposal_and_is_rechecked_before_confirmation(self):
        from apps.assistant import scientific_base
        from apps.assistant.models import PlanProposal

        base=copy.deepcopy(scientific_base.SCIENTIFIC_BASE)
        rule=next(item for item in base['rules'] if item['id']=='R01')
        rule['status_validacao']='validada'
        for evidence_id in rule['evidencias']:
            base['evidence'][evidence_id]['status_validacao']='validada'
        StudyStyleAnswer.objects.create(user=self.user,question_key='Q01',value=['rel'])
        StudyStyleAnswer.objects.create(user=self.user,question_key='Q02',value='nunca')
        self.conversation.context=planning_facts(); self.conversation.save()
        interaction=Interaction.objects.create(message=Message.objects.create(conversation=self.conversation,role='user',text='Quero um cronograma'))

        with patch.object(scientific_base,'SCIENTIFIC_BASE',base):
            result=plan_response(interaction,self.conversation)
            proposal=PlanProposal.objects.get(pk=result['proposal_id'])
            self.assertEqual(proposal.data['scientific_rule_ids'],['R01','R11','R12'])
            study_sessions=[session for session in proposal.data['sessions'] if session['kind']=='study']
            self.assertTrue(study_sessions)
            self.assertEqual(
                {session['topic'] for session in study_sessions if session.get('self_test')},
                {topic['name'] for topic in proposal.data['facts']['topics']},
            )
            self.assertTrue(all(session['self_test']['minutes'] == 5 for session in study_sessions if session.get('self_test')))
            self.assertEqual(proposal.data['scientific_adaptations'][0]['evidence_ids'],rule['evidencias'])
            StudyStyleAnswer.objects.filter(user=self.user,question_key='Q01').update(value=['rel','exe'])
            StudyStyleAnswer.objects.filter(user=self.user,question_key='Q02').update(value='quase_sempre')
            with self.assertRaises(ValidationError):
                confirm_proposal(self.user,proposal.pk)
            StudyStyleAnswer.objects.filter(user=self.user,question_key='Q01').update(value=['rel'])
            StudyStyleAnswer.objects.filter(user=self.user,question_key='Q02').update(value='nunca')
            confirmed,_=confirm_proposal(self.user,proposal.pk)

        self.assertEqual(confirmed.status,'confirmed')
        descriptions=list(confirmed.events.values_list('description',flat=True))
        self.assertTrue(descriptions)
        self.assertTrue(any('sem consultar o material' in description for description in descriptions), descriptions)

    def test_validated_break_rule_creates_explicit_pause_calendar_events(self):
        from apps.assistant import scientific_base
        from apps.assistant.models import PlanProposal

        StudyStyleAnswer.objects.create(user=self.user, question_key='Q10', value='ate_20')
        self.conversation.context=planning_facts(); self.conversation.save()
        interaction=Interaction.objects.create(message=Message.objects.create(conversation=self.conversation,role='user',text='Quero um cronograma'))

        result=plan_response(interaction,self.conversation)
        proposal=PlanProposal.objects.get(pk=result['proposal_id'])
        pauses=[session for session in proposal.data['sessions'] if session['kind']=='break']
        self.assertTrue(pauses)
        self.assertTrue(all(session['minutes']==5 for session in pauses))

        confirmed,_=confirm_proposal(self.user,proposal.pk)
        pause_events=list(confirmed.events.filter(category=Event.Category.BREAK))
        self.assertEqual(len(pause_events),len(pauses))
        self.assertTrue(all(event.status==Event.Status.PLANNED for event in pause_events))

    def test_admin_review_reject_action_keeps_sources_out_of_rag(self):
        from apps.assistant.admin import EvidenceAdmin
        from django.contrib.admin.sites import AdminSite
        from django.test import RequestFactory
        article=ScientificArticle.objects.create(title='SINTETICO',citation='Fixture somente',file='fixture.pdf',status='ready',extracted={'chunks':[{'page':1,'text':'Texto sintetico para testar aprendizagem e revisao humana de evidencias.'}]})
        evidence=ScientificEvidence.objects.create(article=article,page=1,text=article.extracted['chunks'][0]['text'])
        request=RequestFactory().post('/admin/'); request.user=self.user
        EvidenceAdmin(ScientificEvidence,AdminSite()).reject_evidence(request,ScientificEvidence.objects.filter(pk=evidence.pk))
        evidence.refresh_from_db(); self.assertEqual(evidence.review_status,'rejected'); self.assertFalse(evidence.approved)

    def test_exam_deadline_is_taken_from_owned_calendar_and_cuts_same_day_sessions(self):
        day=timezone.localdate()+timedelta(days=2)
        semester=Semester.objects.create(user=self.user,name='Periodo',start_date=timezone.localdate(),end_date=day+timedelta(days=20))
        subject=Subject.objects.create(user=self.user,semester=semester,name='Calculo')
        exam=Event.objects.create(user=self.user,title='Prova calculo',subject=subject,category='exam',start=timezone.make_aware(datetime.combine(day,clock(10))),end=timezone.make_aware(datetime.combine(day,clock(11))))
        self.conversation.context={'objective':'Preparar para prova de Calculo','availability':[{'weekday':d,'start':'08:00','end':'18:00'} for d in range(7)]}; self.conversation.save()
        facts,_=profile_facts(self.user,self.conversation)
        self.assertEqual(facts['deadline'],day.isoformat())
        result=build_schedule(facts,busy_times(self.user))
        self.assertTrue(all(datetime.fromisoformat(s['end'])<=exam.start for s in result['sessions']))

    def test_component_durations_are_recorded_without_paid_calls(self):
        interaction=Interaction.objects.create(message=Message.objects.create(conversation=self.conversation,role='user',text='Quero um cronograma'))
        run_interaction(interaction.pk)
        self.assertEqual(set(interaction.steps.values_list('component',flat=True)),{'scope','context','planning'})
        self.assertFalse(LLMCall.objects.exists())

    def test_rule_change_after_preview_requires_new_confirmation(self):
        from apps.assistant.models import PlanningRule,PlanProposal
        facts=planning_facts(); self.conversation.context=facts; self.conversation.save()
        proposal=PlanProposal.objects.create(conversation=self.conversation,objective=facts['objective'],data=build_schedule(facts,[]))
        PlanningRule.objects.create(name='Alteracao experimental',parameters={'break_minutes':15},justification='Teste de consistencia',active=True)
        with self.assertRaises(ValidationError): confirm_proposal(self.user,proposal.pk)
        self.assertFalse(Event.objects.filter(user=self.user).exists())

    def test_context_collects_remaining_information_without_repeating_known_goal(self):
        first=Interaction.objects.create(message=Message.objects.create(conversation=self.conversation,role='user',text='Quero um cronograma',payload={'facts':{'objective':'Aprender calculo'}}))
        run_interaction(first.pk)
        reply=self.conversation.messages.filter(role='assistant').last()
        self.assertNotIn('objective',reply.payload['missing'])
        deadline=(timezone.localdate()+timedelta(days=10)).isoformat()
        second=Interaction.objects.create(message=Message.objects.create(conversation=self.conversation,role='user',text=f'Conteudos: limites, derivadas; prazo {deadline}; segunda e quarta das 18h as 20h'))
        run_interaction(second.pk)
        self.assertEqual(self.conversation.messages.filter(role='assistant').last().payload['kind'],'proposal')


@unittest.skipUnless(os.environ.get('RUN_AGENT_DOCUMENT_BENCH')=='1','Explicit 700-page document benchmark')
@override_settings(AGENT_PROVIDER='local',AGENT_EXTERNAL_CALLS_ENABLED=False)
class ComplexDocumentsTests(TestCase):
    setUp=ContinuityIntegrationTests.setUp
    def test_ten_pdfs_seventy_pages_each_without_openai(self):
        self.client.force_login(self.user)
        files=[]
        for number in range(10):
            data=text_pdf([f'MATERIAL SINTETICO {number}, pagina {page}. Calculo: limites e derivadas. Revisar funcoes e resolver exercicios de variacao.' for page in range(70)])
            files.append(SimpleUploadedFile(f'synthetic-{number}.pdf',data,content_type='application/pdf'))
        start=time.monotonic()
        response=self.client.post(reverse('assistant:start_conversation'),{'message':'Analisar PDFs de calculo','request_key':str(uuid.uuid4()),'files':files})
        self.assertEqual(response.status_code,202,response.content)
        call_command('agent_worker',once=True,stdout=io.StringIO())
        conversation=Conversation.objects.get(pk=response.json()['conversation_id'])
        self.assertEqual(sum(conversation.documents.values_list('pages',flat=True)),700)
        self.assertEqual(conversation.documents.filter(status='ready',progress=100).count(),10)
        self.assertTrue(retrieve(conversation,'taxa de variacao e derivadas'))
        self.assertFalse(LLMCall.objects.exists())
        Path('.cache/document-benchmark.json').write_text(json.dumps({'synthetic':True,'pdfs':10,'pages':700,'duration_seconds':round(time.monotonic()-start,3),'external_calls':0,'processed_documents':10}),encoding='utf-8')
