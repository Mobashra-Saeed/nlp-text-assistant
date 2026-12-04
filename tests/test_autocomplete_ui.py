from pathlib import Path
import unittest
from unittest.mock import patch

from app import app


class AutocompleteUiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_autocomplete_control_is_exposed_in_the_ui(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('editor-autocomplete', html)
        self.assertIn('autocomplete-results', html)
        self.assertNotIn('autocomplete-input', html)
        self.assertIn('id="benchmark-dataset"', html)
        self.assertIn('value="real_benchmark_500" selected', html)

    def test_benchmark_displays_typo_only_correction_metrics(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('Dataset rows (typos / identity):', html)
        self.assertIn('id="val-typo-top1"', html)
        self.assertIn('id="val-typo-top5"', html)

    def test_diagnostics_reports_corpus_source_and_index_sizes(self):
        response = self.client.get('/api/diagnostics')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(),
            {
                "corpus_source": "bundled_json",
                "corpus_tokens": 981716,
                "vocabulary_words": 40234,
                "soundex_keys": 3402,
            },
        )

    @patch("app.nlp_engine.evaluate_benchmark", return_value={})
    def test_benchmark_api_defaults_to_real_typo_dataset(self, evaluate_benchmark):
        response = self.client.post('/api/evaluate', json={})
        expected_path = Path(__file__).resolve().parent.parent / "misspelled-words" / "real_benchmark_500.csv"

        self.assertEqual(response.status_code, 200)
        evaluate_benchmark.assert_called_once_with(str(expected_path))
        self.assertEqual(response.get_json()["benchmark_file"], "misspelled-words/real_benchmark_500.csv")

    @patch("app.nlp_engine.evaluate_benchmark", return_value={})
    def test_benchmark_api_can_select_original_dataset(self, evaluate_benchmark):
        response = self.client.post(
            '/api/evaluate',
            json={"dataset": "benchmark_500"},
        )
        expected_path = Path(__file__).resolve().parent.parent / "benchmark_500.csv"

        self.assertEqual(response.status_code, 200)
        evaluate_benchmark.assert_called_once_with(str(expected_path))
        self.assertEqual(response.get_json()["benchmark_file"], "benchmark_500.csv")

    @patch("app.nlp_engine.evaluate_benchmark")
    def test_benchmark_api_rejects_unknown_dataset(self, evaluate_benchmark):
        response = self.client.post(
            '/api/evaluate',
            json={"dataset": "..\\private.csv"},
        )

        self.assertEqual(response.status_code, 400)
        evaluate_benchmark.assert_not_called()

    @patch("app.nlp_engine.evaluate_benchmark")
    def test_benchmark_api_rejects_non_object_json(self, evaluate_benchmark):
        response = self.client.post('/api/evaluate', json=["real_benchmark_500"])

        self.assertEqual(response.status_code, 400)
        evaluate_benchmark.assert_not_called()


if __name__ == '__main__':
    unittest.main()
