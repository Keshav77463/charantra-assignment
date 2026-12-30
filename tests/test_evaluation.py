"""Metric checks on independent examples with known mistakes and denominators."""
import unittest

from evals.evaluate import evaluate
from evals.metrics import document_retrieval_metrics


class EvaluationMetricsTests(unittest.TestCase):
    def setUp(self):
        self.labels = [
            {"id":"q1", "answerable":True, "key_facts":[["Alpha"],["12"]], "expected_docs":["a.pdf","alternative.pdf"]},
            {"id":"q2", "answerable":True, "key_facts":[["Beta"]], "expected_docs":["b.pdf"]},
            {"id":"q3", "answerable":False, "key_facts":[]},
            {"id":"q4", "answerable":False, "key_facts":[]},
        ]
        self.predictions = [
            {"id":"q1", "answerable":True, "answer":"Alpha has 12 partners.", "citations":[{"doc":"a.pdf","locator":"page 1"}]},
            {"id":"q2", "answerable":False, "answer":"Not found.", "citations":[]},
            {"id":"q3", "answerable":True, "answer":"An unsupported claim.", "citations":[{"doc":"missing.pdf","locator":"page 1"}]},
            {"id":"q4", "answerable":False, "answer":"Not found.", "citations":[]},
        ]
        self.locators = {("a.pdf","page 1"),("b.pdf","page 2")}

    def test_confusion_matrix_and_fact_citation_metrics(self):
        report = evaluate(self.predictions, self.labels, self.locators)
        self.assertEqual(report["passed"], 2)
        self.assertEqual(report["strict_check_pass_rate"], .5)
        metrics = report["metrics"]
        a = metrics["answerability"]
        self.assertEqual(a["confusion_matrix"], {"tp":1,"fp":1,"fn":1,"tn":1})
        for key in ["precision","recall","f1","decision_accuracy","unanswerable_rejection_rate"]:
            self.assertEqual(a[key], .5)
        self.assertEqual(metrics["required_fact_recall"]["value"], .6667)
        self.assertEqual(metrics["citation_locator_validity"]["value"], .5)
        self.assertEqual(metrics["citation_coverage"]["value"], .5)
        self.assertEqual(metrics["cited_reference_document_hit_rate"]["value"], .5)

    def test_retrieval_ranks_and_reference_overlap_are_document_level(self):
        traces = {"q1":["noise.pdf","a.pdf","a.pdf","alternative.pdf"], "q2":["noise.pdf"]}
        r = document_retrieval_metrics(self.labels, traces, k=2)
        self.assertEqual(r["evaluated_questions"], 2)
        self.assertEqual(r["hit_rate_at_k"], .5)
        self.assertEqual(r["mrr_at_k"], .25)
        self.assertEqual(r["listed_source_precision_at_k"], .25)
        self.assertEqual(r["listed_source_recall_at_k"], .25)

    def test_duplicate_chunks_do_not_inflate_document_precision(self):
        r = document_retrieval_metrics(self.labels[:1], {"q1":["a.pdf","a.pdf","noise.pdf"]}, k=2)
        self.assertEqual(r["results"][0]["retrieved_documents"], ["a.pdf","noise.pdf"])
        self.assertEqual(r["listed_source_precision_at_k"], .5)

    def test_empty_retrieval_is_a_miss_but_missing_trace_is_unmeasured(self):
        r = document_retrieval_metrics(self.labels, {"q1":[]}, k=5)
        self.assertEqual(r["hit_rate_at_k"], 0)
        self.assertEqual(r["evaluated_questions"], 1)
        self.assertEqual(r["missing_trace_ids"], ["q2"])
        absent = document_retrieval_metrics(self.labels, None)
        self.assertIsNone(absent["hit_rate_at_k"])

    def test_valid_locator_does_not_imply_relevant_support(self):
        p = {"id":"q1","answerable":True,"answer":"Alpha has 12 partners.",
             "citations":[{"doc":"b.pdf","locator":"page 2"}]}
        report = evaluate([p], self.labels[:1], self.locators)
        self.assertEqual(report["metrics"]["citation_locator_validity"]["value"], 1)
        self.assertEqual(report["metrics"]["cited_reference_document_hit_rate"]["value"], 0)
        self.assertEqual(report["passed"], 0)

    def test_missing_and_invalid_predictions_are_not_counted_as_correct(self):
        p = {"id":"q3","answerable":"false","answer":"","citations":[]}
        report = evaluate([p], self.labels[2:], self.locators)
        a = report["metrics"]["answerability"]
        self.assertEqual(report["passed"], 0)
        self.assertEqual(a["evaluated_questions"], 0)
        self.assertEqual(a["missing_prediction_ids"], ["q4"])
        self.assertEqual(a["invalid_prediction_ids"], ["q3"])
        self.assertIsNone(a["precision"])

    def test_zero_denominators_are_explicit(self):
        report = evaluate(self.predictions[3:], self.labels[3:], self.locators)
        self.assertIsNone(report["metrics"]["answerability"]["recall"])
        self.assertIsNone(report["metrics"]["citation_locator_validity"]["value"])
        self.assertEqual(report["strict_check_pass_rate"], 1)
        empty = evaluate([], [], set())
        self.assertIsNone(empty["strict_check_pass_rate"])

    def test_duplicate_ids_and_invalid_k_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate([self.predictions[0],self.predictions[0]], self.labels, self.locators)
        with self.assertRaises(ValueError):
            document_retrieval_metrics(self.labels, {}, 0)


if __name__ == "__main__":
    unittest.main()
