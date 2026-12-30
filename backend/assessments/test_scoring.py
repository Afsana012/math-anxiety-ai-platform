from unittest import TestCase

from assessments.scoring import anxiety_score, topic_status


class ScoringTests(TestCase):
    def test_one_answer_is_not_enough_evidence(self):
        self.assertEqual(topic_status(0, 1), "Not enough evidence")

    def test_status_bands(self):
        self.assertEqual(
            [topic_status(c, 5) for c in (5, 3, 2, 1)],
            ["Strong", "Moderate", "Needs Practice", "Weak"],
        )

    def test_anxiety_score(self):
        self.assertEqual(anxiety_score([1, 3, 5]), 9)
        with self.assertRaises(ValueError):
            anxiety_score([0, 3])
