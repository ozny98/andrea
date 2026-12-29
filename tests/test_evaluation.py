import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'evaluation'))
import fixtures
import score_runs
import run as evaluation_run


class EvaluationTest(unittest.TestCase):
    def test_fixture_is_deterministic_and_scan_has_no_text_layer(self):
        from pypdf import PdfReader
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            names = fixtures.write_sources(first)
            self.assertEqual(names, fixtures.write_sources(second))
            for name in names:
                self.assertEqual((Path(first) / name).read_bytes(), (Path(second) / name).read_bytes())
            page = PdfReader(Path(first) / 'scan.pdf').pages[0]
            self.assertFalse(page.extract_text().strip())
            self.assertTrue(page['/Resources']['/XObject']['/Im0']['/Subtype'] == '/Image')
            self.assertIn('1/2 = 2/4', PdfReader(Path(first) / 'equations.pdf').pages[0].extract_text())

    def test_pair_scoring_and_missing_data(self):
        base = {'task_id': 'fractions', 'trial': 1,
                'config': {'model': 'example', 'provider_version': 'test', 'temperature': 0,
                           'output_limit': 100, 'harness_version': 'test'},
                'tool_calls': [{'tool': 'search', 'arguments': {'query': 'fraction'}, 'retrieval': True}]*2,
                'token_usage': None, 'resume': None,
                'review': {'citations': [{'verdict': 'unsupported'}], 'facts': [{'verdict': 'incorrect'}],
                           'rubric': dict.fromkeys(score_runs.RUBRIC, 1)}}
        a, b = {**base, 'workflow': 'A'}, {**base, 'workflow': 'B', 'review': None}
        results = score_runs.compare({'runs': [a, b]})['runs']
        self.assertEqual(results[0]['repeated_retrievals'], 1)
        self.assertEqual(results[0]['unsupported_citations'], 1)
        self.assertEqual(results[0]['factual_errors'], 1)
        self.assertIsNone(results[1]['unsupported_citations'])
        self.assertIsNone(results[0]['token_usage'])
        with self.assertRaises(ValueError):
            score_runs.compare({'runs': [a]})
        with self.assertRaises(ValueError):
            score_runs.compare({'runs': [a, {**b, 'config': {'model': 'other'}}]})

    def test_ground_truth_is_separate_and_references_generated_sources(self):
        truth = json.loads((ROOT / 'evaluation/ground_truth.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            files = set(fixtures.write_sources(directory))
        for question in truth['retrieval_questions']:
            self.assertTrue(question['relevant'])
            for item in question['relevant']:
                self.assertIn(item['source'], files)
                self.assertTrue(item['quote'])

    def test_end_to_end_evaluation_counts_unreadable_scan(self):
        result = evaluation_run.evaluate()
        scan = next(q for q in result['retrieval']['queries'] if q['id'] == 'scan')
        self.assertEqual(scan['recall_at_5'], 0)
        self.assertEqual(result['ingestion']['pages_without_text']['scan.pdf'], [1])
        self.assertEqual(result['retrieval']['citation_reference_errors'], 0)
        self.assertIsNone(scan['output_tokens'])


if __name__ == '__main__':
    unittest.main()
