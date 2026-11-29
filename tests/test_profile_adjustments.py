import json
from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User,StudentProfile,BehavioralAnswer
from apps.planner.models import StudyStyleAnswer
from apps.accounts.questionnaires import BEHAVIOR,LEARNING,VERSION,report
from apps.accounts.profile_data import profile_progress
from apps.academics.models import EducationEnrollment
from apps.calendar_app.models import RoutineCommitment,Event

class ProfileAdjustmentTests(TestCase):
 def setUp(self):
  self.user=User.objects.create_user('adjust','adjust@example.com','test-password',first_name='Ana');self.client.force_login(self.user)
  self.profile=StudentProfile.objects.create(user=self.user)
 def answer(self,key,value,kind='behavior'):
  return self.client.post(reverse('accounts:question_autosave',args=[kind]),json.dumps({'key':key,'value':value,'version':VERSION}),content_type='application/json')
 def test_two_independent_sets_and_preserved_compatible_answers(self):
  self.assertEqual((len(BEHAVIOR),len(LEARNING)),(28,15))
  BehavioralAnswer.objects.create(user=self.user,question_key='B01',value=4)
  StudyStyleAnswer.objects.create(user=self.user,question_key='Q02',value='as_vezes')
  self.assertEqual(report(self.user,'behavior')['answered'],1);self.assertEqual(report(self.user,'learning')['answered'],1)
  self.assertEqual(len(profile_progress(self.user)['steps']),7)
  self.assertContains(self.client.get('/contas/perfil/behavior/'),'quiz-form')
 def test_autosave_scoring_and_missingness(self):
  self.assertEqual(self.answer('B01',5).status_code,200)
  self.assertTrue(all(d['score'] is None for d in report(self.user,'behavior')['dimensions']))
  for q in BEHAVIOR:self.assertEqual(self.answer(q['id'],5).status_code,200)
  r=report(self.user,'behavior');self.assertTrue(all(d['score'] is not None for d in r['dimensions']))
  focus=next(d for d in r['dimensions'] if d['key']=='focus');self.assertEqual(focus['score'],75)
  self.assertEqual(self.answer('NOPE',4).status_code,400);self.assertEqual(self.answer('P01',99).status_code,400)
 def test_retake_does_not_erase_other_quiz_and_history_remains(self):
  self.answer('B01',4);self.answer('Q02','as_vezes','learning')
  self.client.post(reverse('accounts:question_retake',args=['behavior']))
  self.assertEqual(report(self.user,'behavior')['answered'],0);self.assertEqual(report(self.user,'learning')['answered'],1)
  self.assertTrue(self.user.profileobservation_set.filter(section='behavior').exists())
 def test_habits_no_numeric_limits_and_keeps_legacy_data(self):
  self.profile.preferred_study_minutes=45;self.profile.habits={'frequency':'4'};self.profile.save()
  r=self.client.get('/contas/perfil/habits/')
  for key in ('preferred_study_minutes','max_daily_study_minutes','weekly_goal_hours'):self.assertNotIn(key,r.context['form'].fields)
  self.client.post('/contas/perfil/habits/',{'peak_shift':'evening','environment':'Casa','formats':['reading']})
  self.profile.refresh_from_db();self.assertEqual(self.profile.preferred_study_minutes,45);self.assertEqual(self.profile.habits['frequency'],'4')
 def test_multiple_education_and_primary_selection_owned(self):
  url=reverse('academics:education_create')
  for name in ('Ciência da Computação','Meu curso fora do catálogo'):
   r=self.client.post(url,{'name':name,'kind':'undergraduate','status':'ongoing','main':'on'})
   self.assertEqual(r.status_code,302,getattr(r,'context',None))
  self.assertEqual(EducationEnrollment.objects.filter(user=self.user).count(),2);self.assertEqual(EducationEnrollment.objects.filter(main=True).count(),1)
  other=User.objects.create_user('outsider','outside@example.com','test-password');self.client.force_login(other)
  self.assertEqual(self.client.get(reverse('academics:education_edit',args=[EducationEnrollment.objects.first().pk])).status_code,404)
 def test_split_fixed_commitment_uses_same_series_records(self):
  r=self.client.post(reverse('accounts:routine_create'),{'title':'Trabalho','kind':'work','weekdays':['0'],'start_time':'07:00','end_time':'11:00','second_start':'12:30','second_end':'17:30','start_date':'2026-11-30','end_date':'2026-12-07','confirm':'on'})
  self.assertEqual(r.status_code,302,getattr(r,'context',None));self.assertEqual(RoutineCommitment.objects.count(),2);self.assertEqual(Event.objects.count(),4)

 def test_ongoing_degree_is_new_option_without_reclassifying_legacy_higher(self):
  self.profile.education_level='higher';self.profile.save()
  response=self.client.get('/contas/perfil/academic/')
  choices=dict(response.context['form'].fields['education_level'].choices)
  self.assertEqual(choices['higher'],'Ensino superior');self.assertEqual(choices['higher_ongoing'],'Graduação em andamento')
  self.assertEqual(self.client.post('/contas/perfil/academic/',{'education_level':'higher_ongoing'}).status_code,302)
  self.profile.refresh_from_db();self.assertEqual(self.profile.education_level,'higher_ongoing')
