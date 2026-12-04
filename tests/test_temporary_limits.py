from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from apps.assistant.limits import LimitReached, reserve
from apps.assistant.models import AgentPolicy, Conversation, Interaction, Message, ModelPrice, UserQuota
from apps.assistant.temporary_limits import effective_policy, quotas_suspended


class TemporaryPolicyTests(SimpleTestCase):
    def test_override_expires_and_does_not_mutate_stored_policy(self):
        policy = AgentPolicy(input_tokens=6000)
        with override_settings(AGENT_UNRESTRICTED_UNTIL=(timezone.now()+timedelta(hours=1)).isoformat()):
            self.assertTrue(quotas_suspended())
            self.assertEqual(effective_policy(policy).input_tokens, 200000)
            self.assertEqual(policy.input_tokens, 6000)
        with override_settings(AGENT_UNRESTRICTED_UNTIL=(timezone.now()-timedelta(seconds=1)).isoformat()):
            self.assertFalse(quotas_suspended())
            self.assertIs(effective_policy(policy), policy)

    @override_settings(AGENT_UNRESTRICTED_UNTIL='2026-12-05T00:00:00')
    def test_naive_deadline_does_not_enable_override(self):
        self.assertFalse(quotas_suspended())


class TemporaryAdmissionTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user('temporary-limits')
        conversation = Conversation.objects.create(user=user)
        self.interaction = Interaction.objects.create(message=Message.objects.create(conversation=conversation, role='user', text='Estudar'))
        AgentPolicy.objects.create(interaction_tokens=200, daily_tokens=200, monthly_tokens=200,
                                   global_monthly_tokens=200, calls_per_interaction=1, calls_per_minute=1)
        UserQuota.objects.create(user=user, daily_tokens=1, monthly_tokens=1)
        self.override = override_settings(AGENT_UNRESTRICTED_UNTIL=(timezone.now()+timedelta(hours=1)).isoformat())

    def test_quota_bypass_applies_to_reservations_and_expires(self):
        with self.override:
            for _ in range(3):
                reserve(self.interaction, 'generation', 'gpt-6-luna', 'mock', 50000, 16000)
        with override_settings(AGENT_UNRESTRICTED_UNTIL=''):
            with self.assertRaises(LimitReached):
                reserve(self.interaction, 'generation', 'gpt-6-luna', 'mock', 100, 100)

    def test_financial_credit_is_still_required(self):
        ModelPrice.objects.create(model='gpt-6-luna', version='test', input_per_million=1,
                                  cached_per_million=0, output_per_million=2)
        with self.override, self.assertRaisesMessage(LimitReached, 'Bloqueio financeiro'):
            reserve(self.interaction, 'generation', 'gpt-6-luna', 'openai', 50000, 16000)
