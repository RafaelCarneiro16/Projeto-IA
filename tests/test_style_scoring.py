import unittest

from apps.planner import style


def answers(value=3, **overrides):
    data = {question.key: value for question in style.QUESTIONS}
    data.update(overrides)
    return data


class QuestionnaireDefinitionTests(unittest.TestCase):
    def test_ten_unique_questions_with_one_direct_and_one_reversed_item_per_dimension(self):
        self.assertEqual(len(style.QUESTIONS), 10)
        self.assertEqual(len(style.QUESTION_KEYS), 10)
        for dimension in style.DIMENSIONS:
            items = [q for q in style.QUESTIONS if q.dimension == dimension]
            self.assertEqual(sorted(q.reverse for q in items), [False, True], dimension)
        self.assertEqual({q.dimension for q in style.QUESTIONS}, set(style.DIMENSIONS))


class ScoringTests(unittest.TestCase):
    def test_neutral_answers_score_three_everywhere(self):
        self.assertEqual(set(style.compute_scores(answers()).values()), {3.0})

    def test_reversed_items_are_flipped(self):
        scores = style.compute_scores(answers(adi_1=5, adi_2=1))
        self.assertEqual(scores["adiamento"], 5.0)
        scores = style.compute_scores(answers(adi_1=1, adi_2=5))
        self.assertEqual(scores["adiamento"], 1.0)

    def test_agreeing_with_both_items_cancels_out(self):
        self.assertEqual(style.compute_scores(answers(adi_1=5, adi_2=5))["adiamento"], 3.0)

    def test_partial_answers_only_score_answered_dimensions(self):
        self.assertEqual(set(style.compute_scores({"org_1": 4, "org_2": 2})), {"organizacao"})

    def test_out_of_range_answer_is_rejected(self):
        for bad in (0, 6):
            with self.assertRaises(ValueError):
                style.compute_scores({"org_1": bad})

    def test_levels_and_descriptions_never_label_the_person(self):
        self.assertEqual([style.level(v) for v in (1, 2.5, 3, 3.5, 5)], ["low", "low", "mid", "high", "high"])
        described = style.describe(style.compute_scores(answers(adi_1=5, adi_2=1, dis_1=1, dis_2=5)))
        by_dimension = {item["dimension"]: item for item in described}
        self.assertEqual(by_dimension["adiamento"]["level"], "high")
        self.assertEqual(by_dimension["distracao"]["level"], "low")
        self.assertEqual(by_dimension["rotina"]["text"], style.NEUTRAL_TEXT)
        self.assertEqual(len(described), 5)

    def test_traits_skip_the_middle_and_are_short_phrases(self):
        found = style.traits(style.compute_scores(answers(adi_1=5, adi_2=1, pre_1=1, pre_2=5)))
        self.assertEqual(found, ["tende a deixar para perto do prazo", "prefere estudo distribuído ao longo do tempo"])

    def test_procrastination_level_is_the_rounded_adiamento_score(self):
        self.assertEqual(style.procrastination_level({"adiamento": 1.0}), 1)
        self.assertEqual(style.procrastination_level({"adiamento": 2.5}), 3)
        self.assertEqual(style.procrastination_level({"adiamento": 5.0}), 5)
