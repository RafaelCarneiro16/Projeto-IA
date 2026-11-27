import io
import json
import logging
import subprocess
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command, CommandError
from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase, SimpleTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.assistant.finance import financial_snapshot, record_budget_alerts
from apps.assistant.limits import LimitReached, reserve, settle
from apps.assistant.models import AgentPolicy, BudgetAlert, Conversation, CreditPurchase, Interaction, LLMCall, Message, ModelPrice
from apps.assistant.providers import complete, ProviderUnavailable
from config.security import DatabaseSecretFilter, SecretRedactionFilter


def fixtures():
    user=get_user_model().objects.create_user('finance','finance@example.com')
    conversation=Conversation.objects.create(user=user)
    interaction=Interaction.objects.create(message=Message.objects.create(conversation=conversation,role='user',text='Explique derivadas'))
    policy=AgentPolicy.current()
    CreditPurchase.objects.create(amount_usd=5,reference='initial-test')
    price=ModelPrice.objects.create(model='gpt-6-luna',version='official-rates-test',input_per_million=Decimal('.10'),cached_per_million=Decimal('.01'),output_per_million=Decimal('.50'),cache_write_per_million=Decimal('.125'),cache_write_12h_per_million=Decimal('.25'))
    return user,interaction,policy,price


@override_settings(AGENT_PROVIDER='openai',AGENT_EXTERNAL_CALLS_ENABLED=True,OPENAI_API_KEY='synthetic-test-secret-only')
class PrepaidFinanceTests(TestCase):
    def setUp(self):
        self.user,self.interaction,self.policy,self.price=fixtures()

    def historic_call(self,cost,**extra):
        values={'interaction':self.interaction,'provider':'openai','model':'gpt-6-luna','component':'generation','reserved_tokens':100,'reserved_usd':cost,'cost_usd':cost,'input_tokens':50,'output_tokens':50,'status':'succeeded',**extra}
        return LLMCall.objects.create(**values)

    def test_initial_balance_and_fixed_margin(self):
        budget=financial_snapshot()
        self.assertEqual(budget['credits'],Decimal('5'))
        self.assertEqual(budget['stop'],Decimal('4.75'))
        self.assertEqual(budget['balance'],Decimal('5'))
        self.assertEqual(budget['available'],Decimal('4.75'))

    def test_spending_does_not_reset_on_month_change(self):
        call=self.historic_call(Decimal('4.75'))
        LLMCall.objects.filter(pk=call.pk).update(created_at=timezone.now()-timedelta(days=70))
        with self.assertRaises(LimitReached): reserve(self.interaction,'generation','gpt-6-luna','openai',1000,100)
        self.assertEqual(financial_snapshot()['available'],0)

    def test_deleting_a_conversation_cannot_erase_financial_history(self):
        from django.db.models.deletion import ProtectedError
        self.historic_call(Decimal('4.75'))
        with self.assertRaises(ProtectedError): self.interaction.message.conversation.delete()
        self.assertEqual(financial_snapshot()['consumed'],Decimal('4.75'))

    def test_reservation_blocks_before_reaching_limit(self):
        self.historic_call(Decimal('4.74999'))
        with self.assertRaises(LimitReached): reserve(self.interaction,'generation','gpt-6-luna','openai',1000,1000)
        self.assertEqual(LLMCall.objects.count(),1)
        self.assertGreaterEqual(financial_snapshot()['balance'],Decimal('.25'))

    def test_unknown_reservations_stay_committed_across_months(self):
        call=self.historic_call(Decimal('4.75'),cost_usd=None,status='unknown',input_tokens=None,output_tokens=None)
        LLMCall.objects.filter(pk=call.pk).update(created_at=timezone.now()-timedelta(days=70))
        budget=financial_snapshot()
        self.assertEqual(budget['reserved'],Decimal('4.75')); self.assertEqual(budget['unknown'],1)
        with self.assertRaises(LimitReached): reserve(self.interaction,'generation','gpt-6-luna','openai',100,100)

    def test_mock_usage_does_not_spend_cash(self):
        self.historic_call(Decimal('99'),provider='mock')
        self.assertEqual(financial_snapshot()['committed'],0)

    def test_manual_purchase_extends_balance_but_never_erases_spending(self):
        self.historic_call(Decimal('4.75'))
        CreditPurchase.objects.create(amount_usd=5,reference='second-manual-purchase',recorded_by=self.user)
        budget=financial_snapshot()
        self.assertEqual(budget['credits'],10); self.assertEqual(budget['consumed'],Decimal('4.75'))
        self.assertEqual(budget['stop'],Decimal('9.75')); self.assertEqual(budget['available'],5)
        self.assertEqual(budget['margin'],Decimal('.25'))

    def test_manual_credits_are_immutable_and_positive(self):
        purchase=CreditPurchase.objects.first(); purchase.amount_usd=100
        with self.assertRaises(ValidationError): purchase.save()
        with self.assertRaises(ValidationError): purchase.delete()
        with self.assertRaises(ValidationError): CreditPurchase.objects.create(amount_usd=-1,reference='negative')

    def test_all_four_alerts_are_deduplicated_and_persistent(self):
        self.historic_call(Decimal('4.75'))
        record_budget_alerts(); record_budget_alerts()
        self.assertEqual(list(BudgetAlert.objects.order_by('threshold').values_list('threshold',flat=True)),[50,80,90,95])
        self.assertEqual(BudgetAlert.objects.count(),4)

    def test_alert_at_fifty_percent_only(self):
        self.historic_call(Decimal('2.5')); record_budget_alerts()
        self.assertEqual(list(BudgetAlert.objects.values_list('threshold',flat=True)),[50])

    def test_settlement_replaces_reservation_without_counting_cache_twice(self):
        call=reserve(self.interaction,'generation','gpt-6-luna','openai',1000,1000)
        settle(call,{'input_tokens':100,'output_tokens':50,'cached_tokens':20,'cache_write_tokens':30,'cache_write_12h_tokens':10,'reasoning_tokens':10},1)
        budget=financial_snapshot()
        # 50 ordinary +20 cached +20 short writes +10 long writes =100 input.
        expected=(Decimal(50)*Decimal('.10')+Decimal(20)*Decimal('.01')+Decimal(20)*Decimal('.125')+Decimal(10)*Decimal('.25')+Decimal(50)*Decimal('.50'))/1000000
        self.assertEqual(budget['consumed'],expected); self.assertEqual(budget['reserved'],0)
        self.assertEqual(budget['tokens'],150)

    @override_settings(AGENT_EXTERNAL_CALLS_ENABLED=False)
    def test_key_alone_does_not_enable_any_paid_call(self):
        with patch('apps.assistant.providers._post') as post:
            with self.assertRaises(ProviderUnavailable) as error: complete(self.interaction,'generation',{'message':'Matemática'})
            self.assertEqual(error.exception.code,'activation_pending')
            post.assert_not_called()
        self.assertFalse(LLMCall.objects.exists())

    def test_official_rates_and_no_cache_or_tier_surcharge_requested(self):
        result={'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'text':'Teste sintético.'})}]}],'usage':{'input_tokens':100,'output_tokens':10}}
        with patch('apps.assistant.providers._post',return_value=result) as post:
            complete(self.interaction,'probe',{'message':'Matemática'},max_output_tokens=96,allow_tools=False)
            request=post.call_args.args[0]
        self.assertEqual(request['model'],'gpt-6-luna'); self.assertEqual(request['service_tier'],'default')
        self.assertEqual(request['max_output_tokens'],96); self.assertNotIn('tools',request)
        self.assertEqual(request['prompt_cache_options'],{'mode':'explicit'})
        self.assertEqual(LLMCall.objects.get().cost_usd,Decimal('.000015'))

    def test_admin_model_selection_uses_allowlist_and_versioned_price(self):
        self.policy.allowed_models=['allowed-synthetic-model']; self.policy.selected_model='allowed-synthetic-model'; self.policy.full_clean(); self.policy.save()
        ModelPrice.objects.create(model='allowed-synthetic-model',version='test-only',input_per_million=Decimal('.1'),cached_per_million=Decimal('.01'),output_per_million=Decimal('.5'))
        response={'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'text':'Resposta sintetica.'})}]}],'usage':{'input_tokens':20,'output_tokens':10}}
        with patch('apps.assistant.providers._post',return_value=response) as post:
            complete(self.interaction,'generation',{'message':'Matemática'})
        self.assertEqual(post.call_args.args[0]['model'],'allowed-synthetic-model')
        self.assertEqual(LLMCall.objects.get().model,'allowed-synthetic-model')
        self.policy.selected_model='outside-allowlist'
        with self.assertRaises(ValidationError): self.policy.full_clean()

    def test_probe_rejects_unsolicited_tools_instead_of_making_second_call(self):
        response={'status':'completed','output':[{'type':'function_call','name':'get_study_context','arguments':'{}','call_id':'not-offered'}],'usage':{'input_tokens':100,'output_tokens':5}}
        with patch('apps.assistant.providers._post',return_value=response) as post:
            with self.assertRaises(ProviderUnavailable): complete(self.interaction,'probe',{'message':'Matemática'},max_output_tokens=96,allow_tools=False)
            self.assertEqual(post.call_count,1)

    def test_http_authentication_and_billing_errors_are_sanitized_and_circuit_break(self):
        cases=[(401,'invalid_api_key','authentication'),(429,'credit_balance_exhausted','insufficient_credit'),(429,'insufficient_quota','insufficient_credit')]
        for status,code,expected in cases:
            with self.subTest(code=code):
                self.policy.provider_block_reason=''; self.policy.save()
                body=io.BytesIO(json.dumps({'error':{'code':code,'message':'synthetic-test-secret-only'}}).encode())
                error=urllib.error.HTTPError('https://api.openai.com/v1/responses',status,'rejected',{},body)
                with patch('apps.assistant.providers.urllib.request.build_opener') as opener:
                    opener.return_value.open.side_effect=error
                    with self.assertRaises(ProviderUnavailable) as caught: complete(self.interaction,'generation',{'message':'Matemática'})
                    self.assertEqual(caught.exception.code,expected)
                    self.assertNotIn('synthetic-test-secret-only',str(caught.exception))
                    self.assertEqual(opener.return_value.open.call_count,1)
                call=LLMCall.objects.latest('pk')
                self.assertEqual(call.status,'rejected'); self.assertEqual(call.cost_usd,0)
                self.policy.refresh_from_db(); self.assertEqual(self.policy.provider_block_reason,expected)
                with self.assertRaises(LimitReached): reserve(self.interaction,'generation','gpt-6-luna','openai',100,100)
                # Separate interactions keep the per-interaction call cap from masking provider behavior.
                self.interaction=Interaction.objects.create(message=Message.objects.create(conversation=self.interaction.message.conversation,role='user',text='Matemática'))

    def test_429_rate_limit_does_not_retry_or_block_forever(self):
        error=urllib.error.HTTPError('https://api.openai.com/v1/responses',429,'rate limit',{},io.BytesIO(b'{"error":{"code":"rate_limit_exceeded"}}'))
        with patch('apps.assistant.providers.urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect=error
            with self.assertRaises(ProviderUnavailable) as caught: complete(self.interaction,'generation',{'message':'Matemática'})
            self.assertEqual(caught.exception.code,'rate_limit'); self.assertEqual(opener.return_value.open.call_count,1)
        self.policy.refresh_from_db(); self.assertEqual(self.policy.provider_block_reason,'')

    def test_network_timeout_retains_unknown_reservation(self):
        with patch('apps.assistant.providers.urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect=TimeoutError()
            with self.assertRaises(ProviderUnavailable): complete(self.interaction,'generation',{'message':'Matemática'})
        self.assertEqual(LLMCall.objects.get().status,'unknown')
        self.assertGreater(financial_snapshot()['reserved'],0)

    def test_finance_setup_is_idempotent_and_never_renews(self):
        CreditPurchase.objects.all().delete()  # test-only reset before first setup
        call_command('agent_finance_setup',stdout=io.StringIO()); call_command('agent_finance_setup',stdout=io.StringIO())
        self.assertEqual(CreditPurchase.objects.count(),1); self.assertEqual(financial_snapshot()['credits'],5)

    def test_probe_requires_confirmation_before_creating_or_calling(self):
        with patch('apps.assistant.providers._post') as post:
            with self.assertRaises(CommandError): call_command('agent_probe',user=self.user.pk,stdout=io.StringIO())
            post.assert_not_called()

    def test_dashboard_displays_lifetime_balance_and_manual_purchase_permissions(self):
        self.user.is_staff=True; self.user.is_superuser=True; self.user.save()
        self.client.force_login(self.user)
        response=self.client.get(reverse('assistant:dashboard'))
        self.assertContains(response,'Saldo pré-pago cumulativo')
        self.assertEqual(response.context['finance']['stop'],Decimal('4.75'))
        for percentage in ('50%','80%','90%','95%'): self.assertContains(response,percentage)
        self.assertContains(response,reverse('admin:assistant_creditpurchase_add'))


class SecretProtectionTests(SimpleTestCase):
    @override_settings(OPENAI_API_KEY='synthetic-private-key')
    def test_key_is_not_rendered_in_the_public_frontend(self):
        response=self.client.get(reverse('assistant:index'))
        self.assertEqual(response.status_code,200)
        self.assertNotContains(response,'synthetic-private-key')
    @override_settings(OPENAI_API_KEY='synthetic-private-key')
    def test_logging_filter_redacts_formatted_message_and_traceback(self):
        try:
            raise ValueError('synthetic-private-key')
        except ValueError:
            import sys
            record=logging.LogRecord('test',logging.ERROR,'file',1,'key=%s',('synthetic-private-key',),sys.exc_info())
        SecretRedactionFilter().filter(record)
        rendered=logging.Formatter().format(record)
        self.assertNotIn('synthetic-private-key',rendered)
        self.assertIn('[REDACTED]',rendered)

    def test_exception_reporter_masks_key_even_in_debug(self):
        self.assertTrue(DatabaseSecretFilter().is_active(None))
        self.assertNotIn('synthetic-secret',DatabaseSecretFilter().cleanse_setting('OPENAI_API_KEY','synthetic-secret'))

    def test_env_is_ignored_and_not_tracked(self):
        ignored=subprocess.run(['git','check-ignore','.env'],capture_output=True,text=True)
        self.assertEqual(ignored.returncode,0)
        tracked=subprocess.run(['git','ls-files','--','.env'],capture_output=True,text=True)
        self.assertEqual(tracked.stdout.strip(),'')


class ConcurrentPrepaidTests(TransactionTestCase):
    def test_parallel_reservations_preserve_twenty_five_cent_margin(self):
        user,interaction,policy,price=fixtures()
        LLMCall.objects.create(interaction=interaction,provider='openai',model='gpt-6-luna',component='old',status='succeeded',reserved_tokens=0,reserved_usd=0,cost_usd=Decimal('4.7492'),input_tokens=0,output_tokens=0)
        conversation=interaction.message.conversation
        ids=[Interaction.objects.create(message=Message.objects.create(conversation=conversation,role='user',text='Matemática')).pk for _ in range(2)]
        def attempt(pk):
            close_old_connections()
            try:
                reserve(Interaction.objects.select_related('message__conversation__user').get(pk=pk),'generation','gpt-6-luna','openai',1000,1000)
                return True
            except LimitReached:
                return False
            finally:
                close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(attempt,ids))
        self.assertEqual(sorted(results),[False,True])
        self.assertGreaterEqual(financial_snapshot()['balance'],Decimal('.25'))
