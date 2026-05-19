from django.test import TestCase
import json

from .utils import calculate_section_score


class CalculateSectionScoreTests(TestCase):
    def test_single_choice(self):
        answer_sheet = json.dumps({"1": "A", "2": "B"})
        candidate = json.dumps({"1": "A", "2": "C"})
        score = calculate_section_score(answer_sheet, candidate)
        self.assertEqual(score, 1)

    def test_or_option(self):
        answer_sheet = json.dumps({"1": "A,B"})
        candidate = json.dumps({"1": "B"})
        score = calculate_section_score(answer_sheet, candidate)
        self.assertEqual(score, 1)

    def test_and_option_with_list(self):
        answer_sheet = json.dumps({"1": "A/B"})
        candidate = json.dumps({"1": ["A", "B"]})
        score = calculate_section_score(answer_sheet, candidate)
        self.assertEqual(score, 1)

    def test_and_option_with_string(self):
        answer_sheet = json.dumps({"1": "A/B"})
        candidate = json.dumps({"1": "A/B"})
        score = calculate_section_score(answer_sheet, candidate)
        self.assertEqual(score, 1)

    def test_and_option_extra_selection_fails(self):
        answer_sheet = json.dumps({"1": "A/B"})
        candidate = json.dumps({"1": ["A", "B", "C"]})
        score = calculate_section_score(answer_sheet, candidate)
        self.assertEqual(score, 0)
from django.test import TestCase

# Create your tests here.
