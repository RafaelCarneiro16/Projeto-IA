import copy
from datetime import datetime, timedelta
from unittest.mock import patch

from django.test import SimpleTestCase
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.assistant import scientific_base
from apps.assistant.planning import apply_scientific_adaptations, build_schedule, scientific_session_minutes, validate_schedule_intervals
from apps.planner.style import QUESTIONS, QUESTION_KEYS, validate_answer


class ScientificBaseTests(SimpleTestCase):
    def test_imported_questionnaire_has_stable_ids_and_valid_option_codes(self):
        self.assertEqual(len(QUESTIONS), 12)
        self.assertEqual(QUESTION_KEYS, {f"Q{number:02}" for number in range(1, 13)})
        for question in QUESTIONS:
            codes = [option["codigo"] for option in question["opcoes"]]
            self.assertEqual(len(codes), len(set(codes)))

    def test_multiple_choice_answers_respect_cardinality_and_known_options(self):
        question = next(item for item in QUESTIONS if item["id"] == "Q01")
        self.assertTrue(validate_answer(question, ["rel", "gri", "res"]))
        self.assertFalse(validate_answer(question, ["rel", "gri", "res", "exe"]))
        self.assertFalse(validate_answer(question, ["rel", "rel"]))
        self.assertFalse(validate_answer(question, [{"invalid": True}]))

    def test_pending_rules_are_not_applied_even_when_their_triggers_match(self):
        answers = {"Q01": ["rel"], "Q02": "nunca"}
        base = copy.deepcopy(scientific_base.SCIENTIFIC_BASE)
        rule = next(item for item in base["rules"] if item["id"] == "R01")
        rule["status_validacao"] = "pendente"

        with patch.object(scientific_base, "SCIENTIFIC_BASE", base):
            matches = scientific_base.validated_rules_for(answers)

        self.assertEqual([rule["id"] for rule in matches], ["R11", "R12"])

    def test_r06_is_manually_approved_as_a_declared_focus_preference(self):
        base = copy.deepcopy(scientific_base.SCIENTIFIC_BASE)

        with patch.object(scientific_base, "SCIENTIFIC_BASE", base):
            matches = scientific_base.validated_rules_for({"Q10": "20_40"})

        focus_rule = next(rule for rule in matches if rule["id"] == "R06")
        self.assertEqual(focus_rule["support"], "hipotese")
        self.assertEqual(focus_rule["support_label"], "Ajuste experimental do projeto")
        self.assertEqual(scientific_session_minutes(50, {"Q10": "20_40"}, matches), 40)

    def test_rule_statuses_follow_all_linked_evidence_and_preserve_rejections(self):
        rules = [
            {"id": "R01", "status_validacao": "pendente", "evidencias": ["E1", "E2"]},
            {"id": "R02", "status_validacao": "validada", "evidencias": ["E3"]},
            {"id": "R03", "status_validacao": "rejeitada", "evidencias": ["E1"]},
            {"id": "R04", "status_validacao": "pendente", "evidencias": []},
            {"id": "R05", "status_validacao": "validada", "evidencias": []},
        ]
        evidence = {
            "E1": {"status_validacao": "validada"},
            "E2": {"status_validacao": "validada"},
            "E3": {"status_validacao": "pendente"},
        }

        changes = scientific_base.synchronize_rule_validation_statuses(rules, evidence)

        self.assertEqual(changes, [("R01", "validada"), ("R02", "pendente")])
        self.assertEqual(
            [rule["status_validacao"] for rule in rules],
            ["validada", "pendente", "rejeitada", "pendente", "validada"],
        )

    def test_validated_rules_require_all_linked_evidence_and_match_stable_codes(self):
        base = copy.deepcopy(scientific_base.SCIENTIFIC_BASE)
        rule = next(item for item in base["rules"] if item["id"] == "R01")
        rule["status_validacao"] = "validada"
        for evidence_id in rule["evidencias"]:
            base["evidence"][evidence_id]["status_validacao"] = "validada"

        with patch.object(scientific_base, "SCIENTIFIC_BASE", base):
            matches = scientific_base.validated_rules_for({"Q01": ["rel"], "Q02": "nunca"})

        self.assertEqual([item["id"] for item in matches], ["R01", "R11", "R12"])
        autotest_rule = next(item for item in matches if item["id"] == "R01")
        self.assertTrue(autotest_rule["references"])
        self.assertNotIn("answers", autotest_rule)

    def test_incomplete_evidence_blocks_a_rule_and_focus_limits_use_declared_answers(self):
        base = copy.deepcopy(scientific_base.SCIENTIFIC_BASE)
        rule = next(item for item in base["rules"] if item["id"] == "R01")
        rule["status_validacao"] = "validada"
        for evidence_id in rule["evidencias"][1:]:
            base["evidence"][evidence_id]["status_validacao"] = "validada"
        base["evidence"][rule["evidencias"][0]]["status_validacao"] = "pendente"
        with patch.object(scientific_base, "SCIENTIFIC_BASE", base):
            matches = scientific_base.validated_rules_for({"Q01": ["rel"], "Q02": "nunca"})
            self.assertEqual([item["id"] for item in matches], ["R11", "R12"])

        focus_rule = {"action": {"tipo": "limitar_bloco"}}
        self.assertEqual(scientific_session_minutes(50, {"Q10": "ate_20"}, [focus_rule]), 20)
        self.assertEqual(scientific_session_minutes(50, {"Q10": "mais_2h"}, [focus_rule]), 50)

    def test_autotest_rule_is_audited_on_study_sessions(self):
        base = copy.deepcopy(scientific_base.SCIENTIFIC_BASE)
        rule = next(item for item in base["rules"] if item["id"] == "R01")
        rule["status_validacao"] = "validada"
        for evidence_id in rule["evidencias"]:
            base["evidence"][evidence_id]["status_validacao"] = "validada"

        with patch.object(scientific_base, "SCIENTIFIC_BASE", base):
            matches = scientific_base.validated_rules_for({"Q01": ["rel"], "Q02": "nunca"})
        schedule = {
            "sessions": [
                {"kind": "study", "topic": "Álgebra", "minutes": 25, "start": "2026-01-01T09:00:00+00:00"},
                {"kind": "review", "topic": "Álgebra", "minutes": 5, "start": "2026-01-02T09:00:00+00:00"},
            ],
            "topics": [{"name": "Álgebra"}],
            "warnings": [],
            "progress": {},
        }

        adaptations = apply_scientific_adaptations(schedule, matches)

        self.assertEqual(schedule["sessions"][0]["self_test"]["minutes"], 5)
        self.assertEqual(schedule["sessions"][0]["scientific_rule_ids"], ["R01"])
        self.assertNotIn("self_test", schedule["sessions"][1])
        self.assertEqual([item["id"] for item in adaptations], ["R01", "R11", "R12"])

    def planning_schedule(self, topics=None, *, spread_reviews=False, prioritize_assessments=False,
                          prioritize_missed=False, prefer_earlier=False, progress=None, availability=None):
        start = timezone.localdate() + timedelta(days=1)
        facts = {
            "objective": "Planejamento sintético",
            "start_date": start.isoformat(),
            "deadline": (start + timedelta(days=7)).isoformat(),
            "topics": topics or [
                {"name": "Álgebra", "difficulty": 3, "relevance": 3, "concepts": 3, "exercises": 0, "prior": 0, "prerequisites": []},
                {"name": "Geometria", "difficulty": 3, "relevance": 3, "concepts": 3, "exercises": 0, "prior": 0, "prerequisites": []},
            ],
            "availability": availability or [
                {"weekday": weekday, "start": "09:00", "end": "12:00"}
                for weekday in range(7)
            ],
        }
        return build_schedule(
            facts, [], spread_reviews=spread_reviews, prioritize_assessments=prioritize_assessments,
            prioritize_missed=prioritize_missed, prefer_earlier=prefer_earlier, progress=progress,
        )

    def test_reviews_are_spaced_and_pause_rule_creates_calendar_items(self):
        schedule = self.planning_schedule(spread_reviews=True)
        studies = {}
        for session in schedule["sessions"]:
            if session["kind"] == "study":
                studies.setdefault(session["topic"], []).append(session)
        reviews = [session for session in schedule["sessions"] if session["kind"] == "review"]
        self.assertTrue(reviews)
        for review in reviews:
            latest_study = max(session["start"] for session in studies[review["topic"]])
            self.assertLess(latest_study[:10], review["start"][:10])

        pause_rule = {"id": "R07", "name": "Pausas", "action": {"tipo": "inserir_pausa", "parametros": {}}}
        adaptations = apply_scientific_adaptations(schedule, [pause_rule])
        pauses = [session for session in schedule["sessions"] if session["kind"] == "break"]
        self.assertTrue(pauses)
        self.assertTrue(all(session["minutes"] == 5 for session in pauses))
        self.assertEqual([item["id"] for item in adaptations], ["R07"])

    def test_pause_is_not_inserted_over_existing_commitment(self):
        day_start = timezone.make_aware(datetime(2026, 12, 2, 13, 0))
        gap_start, gap_end = day_start + timedelta(minutes=30), day_start + timedelta(minutes=35)
        schedule = {
            'parameters': {'break_minutes': 5},
            'sessions': [
                {'topic': 'TCP', 'kind': 'study', 'start': day_start.isoformat(), 'end': gap_start.isoformat()},
                {'topic': 'UDP', 'kind': 'study', 'start': gap_end.isoformat(),
                 'end': (gap_end + timedelta(minutes=30)).isoformat()},
            ],
            'warnings': [],
        }
        rule = {'id': 'R07', 'action': {'tipo': 'inserir_pausa', 'parametros': {}}}
        busy = [(gap_start, gap_end)]

        self.assertEqual(apply_scientific_adaptations(schedule, [rule], busy=busy), [])
        self.assertEqual([session['kind'] for session in schedule['sessions']], ['study', 'study'])
        validate_schedule_intervals(schedule['sessions'], busy)
        with self.assertRaises(ValidationError):
            validate_schedule_intervals(schedule['sessions'] + schedule['sessions'][:1], busy)

    def test_priority_uses_assessment_deadline_then_weight(self):
        start = timezone.localdate() + timedelta(days=1)
        topics = [
            {"name": "Mais tarde", "difficulty": 3, "relevance": 3, "concepts": 3, "exercises": 0, "prior": 0, "prerequisites": [],
             "assessment_deadline": (start + timedelta(days=3)).isoformat(), "assessment_weight": 100},
            {"name": "Mais cedo", "difficulty": 3, "relevance": 3, "concepts": 3, "exercises": 0, "prior": 0, "prerequisites": [],
             "assessment_deadline": (start + timedelta(days=1)).isoformat(), "assessment_weight": 20},
        ]
        schedule = self.planning_schedule(topics, prioritize_assessments=True)
        first_study = next(session for session in schedule["sessions"] if session["kind"] == "study")
        self.assertEqual(first_study["topic"], "Mais cedo")

    def test_replanning_prioritizes_topics_from_missed_sessions(self):
        progress = {"missed_sessions": [{"topic": "Geometria", "kind": "study", "start": "2026-01-01", "minutes": 25}]}
        schedule = self.planning_schedule(progress=progress, prioritize_missed=True)
        first_study = next(session for session in schedule["sessions"] if session["kind"] == "study")
        self.assertEqual(first_study["topic"], "Geometria")

    def test_start_uses_first_available_date_and_earlier_window_preference(self):
        availability = [
            {"weekday": weekday, "start": start, "end": end}
            for weekday in range(7)
            for start, end in (("09:00", "10:00"), ("23:00", "23:55"))
        ]
        schedule = self.planning_schedule(availability=availability, prefer_earlier=True)
        first = min((session for session in schedule["sessions"] if session["kind"] == "study"), key=lambda item: item["start"])
        self.assertEqual(timezone.localtime(datetime.fromisoformat(first["start"])).hour, 9)
        self.assertEqual(first["start"][:10], schedule["start_date"])
        rules = [
            {"id": "R03", "name": "Início", "action": {"tipo": "antecipar_inicio", "parametros": {}}},
            {"id": "R09", "name": "Janela", "action": {"tipo": "evitar_faixa_horaria", "parametros": {}}},
        ]
        adaptations = apply_scientific_adaptations(schedule, rules)
        self.assertEqual({item["id"] for item in adaptations}, {"R03", "R09"})

    def test_if_then_cues_and_substeps_require_schedule_and_source_material(self):
        schedule = self.planning_schedule()
        schedule["topics"][0]["material_steps"] = [
            {"title": "Resolver exemplo", "source": "material.pdf", "page": 2},
            {"title": "Conferir resultado", "source": "material.pdf", "page": 3},
        ]
        rules = [
            {"id": "R04", "name": "Intenção", "action": {"tipo": "fixar_horario", "parametros": {}}},
            {"id": "R13", "name": "Etapas", "action": {"tipo": "dividir_em_passos", "parametros": {}}},
        ]
        adaptations = apply_scientific_adaptations(schedule, rules)
        self.assertEqual({item["id"] for item in adaptations}, {"R04", "R13"})
        self.assertTrue(all(session.get("implementation_intention") for session in schedule["sessions"] if session["kind"] == "study"))
        self.assertTrue(any(session.get("material_steps") for session in schedule["sessions"] if session["kind"] == "study"))

        no_material_steps = self.planning_schedule()
        adaptations = apply_scientific_adaptations(no_material_steps, [rules[1]])
        self.assertEqual(adaptations, [])
        self.assertIn("nenhuma etapa foi inventada", " ".join(no_material_steps["warnings"]))
