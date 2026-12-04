import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nlp_engine import NLPEngine


class SpellingDictionaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = NLPEngine()

    def test_valid_boutique_is_known(self):
        self.assertTrue(self.engine.is_known("boutique"))

    def test_boutique_typo_gets_dictionary_candidate(self):
        self.assertIn("boutique", self.engine.get_corrections("boutiqe"))

    def test_engine_precomputes_known_words_and_soundex_index(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            missing_counts_path = Path(temp_dir) / "missing_counts.json"
            with patch("nlp_engine.BROWN_WORD_COUNTS_PATH", str(missing_counts_path)):
                with patch(
                    "nlp_engine.brown.words",
                    return_value=["alpha", "beta", "alpha"],
                ):
                    engine = NLPEngine()

        self.assertEqual(engine.vocabulary, {"alpha", "beta"})
        self.assertEqual(
            engine.soundex_to_words[engine.soundex("alpha")],
            {"alpha"},
        )
        self.assertEqual(
            engine.known_words,
            engine.vocabulary | engine.dictionary_vocabulary | engine.custom_vocabulary,
        )
        self.assertTrue(engine.is_known("ALPHA"))
        self.assertEqual(engine.corpus_source, "local_nltk")

    def test_engine_can_start_without_brown_corpus(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            missing_counts_path = Path(temp_dir) / "missing_counts.json"
            with patch("nlp_engine.BROWN_WORD_COUNTS_PATH", str(missing_counts_path)):
                with patch("nlp_engine.brown.words", side_effect=LookupError):
                    with patch.dict("os.environ", {"NLTK_DOWNLOAD_BROWN": "0"}):
                        engine = NLPEngine()

        self.assertEqual(engine.total_words, 0)
        self.assertTrue(engine.is_known("boutique"))
        self.assertIn("boutique", engine.get_corrections("boutiqe"))
        self.assertTrue(engine.autocomplete("bout"))
        self.assertEqual(engine.corpus_source, "dictionary_fallback")

    def test_engine_reports_downloaded_brown_corpus_source(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            missing_counts_path = Path(temp_dir) / "missing_counts.json"
            with patch("nlp_engine.BROWN_WORD_COUNTS_PATH", str(missing_counts_path)):
                with patch.dict("os.environ", {"NLTK_DOWNLOAD_BROWN": "1"}):
                    with patch(
                        "nlp_engine.brown.words",
                        side_effect=[LookupError, ["alpha", "beta"]],
                    ):
                        with patch("nlp_engine.nltk.download", return_value=True):
                            engine = NLPEngine()

        self.assertEqual(engine.corpus_source, "downloaded_nltk")
        self.assertEqual(engine.vocabulary, {"alpha", "beta"})

    def test_engine_loads_bundled_brown_counts_without_downloading(self):
        with patch.dict("os.environ", {"NLTK_DOWNLOAD_BROWN": "0"}):
            with patch("nlp_engine.brown.words", side_effect=AssertionError):
                with patch("nlp_engine.nltk.download", side_effect=AssertionError):
                    engine = NLPEngine()

        self.assertEqual(engine.total_words, 981716)
        self.assertEqual(len(engine.vocabulary), 40234)
        self.assertEqual(len(engine.soundex_to_words), 3402)
        self.assertIn("the", engine.vocabulary)
        self.assertIn(engine.soundex("the"), engine.soundex_to_words)
        self.assertEqual(engine.corpus_source, "bundled_json")

    def test_benchmark_reports_typo_only_and_full_dataset_metrics(self):
        suggestions = {
            "wrng": ["wrong"],
            "speling": ["spewing", "spelling"],
            "word": ["word"],
            "plain": ["plane"],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            benchmark_path = Path(temp_dir) / "benchmark.csv"
            benchmark_path.write_text(
                "misspelled_word,correct_target\n"
                "wrng,wrong\n"
                "speling,spelling\n"
                "word,word\n"
                "plain,plain\n",
                encoding="utf-8",
            )
            with patch.object(
                self.engine,
                "get_corrections",
                side_effect=lambda word, top_n=5: suggestions[word],
            ):
                metrics = self.engine.evaluate_benchmark(str(benchmark_path))

        self.assertEqual(metrics["typo_cases"], 2)
        self.assertEqual(metrics["identity_cases"], 2)
        self.assertEqual(
            (
                metrics["true_positives"],
                metrics["false_positives"],
                metrics["false_negatives"],
                metrics["true_negatives"],
            ),
            (2, 1, 0, 1),
        )
        self.assertEqual(metrics["correct_top1"], 2)
        self.assertEqual(metrics["correct_top5"], 3)
        self.assertEqual(metrics["typo_top1_hits"], 1)
        self.assertEqual(metrics["typo_top5_hits"], 2)
        self.assertEqual(metrics["typo_correction_top1"], 0.5)
        self.assertEqual(metrics["typo_correction_top5"], 1.0)
        self.assertTrue(
            {
                "total_words",
                "true_positives",
                "false_positives",
                "false_negatives",
                "true_negatives",
                "accuracy",
                "precision",
                "recall",
                "f1_score",
                "correct_top1",
                "correct_top5",
                "correction_accuracy_top1",
                "correction_accuracy_top5",
                "execution_time_seconds",
            }.issubset(metrics)
        )


if __name__ == "__main__":
    unittest.main()