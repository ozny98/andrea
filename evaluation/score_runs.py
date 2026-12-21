"""Summarize paired agent traces after independent human review, never infer truth."""
import argparse
from collections import Counter
import json
from pathlib import Path

RUBRIC = ('accuracy', 'evidence', 'pedagogy', 'task_completion')
CONFIG = {'model', 'provider_version', 'temperature', 'output_limit', 'harness_version'}


def summarize(run):
    calls = run['tool_calls']
    signatures = [json.dumps([c['tool'], c['arguments']], sort_keys=True, ensure_ascii=False)
                  for c in calls if c['retrieval']]
    counts = Counter(signatures)
    usage = run['token_usage']
    if usage is not None and (set(usage) != {'input', 'output'} or
                              any(type(v) is not int or v < 0 for v in usage.values())):
        raise ValueError('token_usage must be null or nonnegative integer input/output counts')
    review = run['review']
    if review is None:
        unsupported = errors = unclear_citations = unclear_facts = rubric = None
        citation_count = fact_count = None
    else:
        citations, facts = review['citations'], review['facts']
        citation_count, fact_count = len(citations), len(facts)
        if any(c['verdict'] not in ('supported', 'unsupported', 'unclear') for c in citations):
            raise ValueError('invalid citation verdict')
        if any(f['verdict'] not in ('correct', 'incorrect', 'unclear') for f in facts):
            raise ValueError('invalid fact verdict')
        rubric = review['rubric']
        if set(rubric) != set(RUBRIC) or any(type(v) is not int or not 0 <= v <= 2 for v in rubric.values()):
            raise ValueError('rubric must score each dimension from 0 to 2')
        unsupported = sum(c['verdict'] == 'unsupported' for c in citations)
        errors = sum(f['verdict'] == 'incorrect' for f in facts)
        unclear_citations = sum(c['verdict'] == 'unclear' for c in citations)
        unclear_facts = sum(f['verdict'] == 'unclear' for f in facts)
    if run['resume'] not in (None, 'pass', 'fail'):
        raise ValueError('resume must be pass, fail, or null')
    return {'workflow': run['workflow'], 'task_id': run['task_id'], 'tool_calls': len(calls),
            'retrieval_calls': len(signatures), 'repeated_retrievals': sum(n-1 for n in counts.values()),
            'token_usage': usage, 'unsupported_citations': unsupported, 'factual_errors': errors,
            'citations_reviewed': citation_count, 'facts_reviewed': fact_count,
            'unclear_citations': unclear_citations, 'unclear_facts': unclear_facts,
            'rubric': rubric, 'resume': run['resume']}


def compare(data):
    runs = data['runs']
    pairs = {}
    for run in runs:
        key = (run['task_id'], run['trial'])
        if run['workflow'] not in ('A', 'B'):
            raise ValueError('workflow must be A or B')
        pair = pairs.setdefault(key, {})
        if run['workflow'] in pair:
            raise ValueError(f'duplicate workflow for {key}')
        pair[run['workflow']] = run
    if not pairs:
        raise ValueError('no paired runs')
    summaries = []
    for key, pair in sorted(pairs.items()):
        if set(pair) != {'A', 'B'}:
            raise ValueError(f'missing workflow for {key}')
        # The model, sampling, output limit and harness version must be identical.
        if not CONFIG.issubset(pair['A']['config']) or any(pair['A']['config'][k] is None for k in CONFIG):
            raise ValueError(f'incomplete model configuration for {key}')
        if pair['A']['config'] != pair['B']['config']:
            raise ValueError(f'model configurations differ for {key}')
        for workflow in ('A', 'B'):
            summaries.append({**summarize(pair[workflow]), 'trial': key[1]})
    return {'runs': summaries, 'note': 'Per-run counts only; unknown reviews and token usage remain null.'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('reviewed_traces', type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(json.loads(args.reviewed_traces.read_text(encoding='utf-8'))), indent=2))


if __name__ == '__main__':
    main()
