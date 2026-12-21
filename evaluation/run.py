"""Run the deterministic, local extraction and retrieval evaluation."""
import argparse
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
from pathlib import Path
import platform
import re
import resource
import statistics
import subprocess
import sys
import tempfile
import time

from fixtures import write_sources

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / 'engine' / 'andrea.py'
TRUTH = Path(__file__).with_name('ground_truth.json')


def worker(command):
    start = time.perf_counter()
    result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
    elapsed = (time.perf_counter() - start) * 1000
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    if sys.platform == 'darwin':
        peak //= 1024
    print(json.dumps({'returncode': result.returncode, 'stdout': result.stdout,
                      'stderr': result.stderr, 'elapsed_ms': round(elapsed, 3),
                      'peak_rss_kib': peak}))


def measured(*args, allow_failure=False):
    result = subprocess.run([sys.executable, __file__, '--worker', sys.executable,
                             str(ENGINE), *map(str, args)], capture_output=True, text=True, check=True)
    record = json.loads(result.stdout)
    if record['returncode'] != 0 and not allow_failure:
        raise RuntimeError(f"Command {args[0]} failed: {record['stdout']} {record['stderr']}")
    return record


def normalized(text):
    return ' '.join(text.casefold().split())


def evaluate(extractor='basic'):
    truth = json.loads(TRUTH.read_text())
    try:
        pypdf_version = version('pypdf')
    except PackageNotFoundError:
        pypdf_version = None
    with tempfile.TemporaryDirectory(prefix='andrea-eval-') as tmp:
        vault = Path(tmp) / 'vault'
        measured('init', vault, '--title', 'Evaluation', '--subject', 'Mixed', '--audience', '12', '--language', 'English')
        names = write_sources(vault / '1-Materials')
        hashes = {name: hashlib.sha256((vault / '1-Materials' / name).read_bytes()).hexdigest() for name in names}
        ingest = measured('ingest', vault, '--extractor', extractor, allow_failure=True)
        registry = json.loads((vault / '.andrea/sources.json').read_text())
        passages = []
        for sid, source in registry.items():
            data = vault / '.andrea/passages' / (sid + '.jsonl')
            if data.exists():
                for line in data.read_text().splitlines():
                    row = json.loads(line)
                    passages.append({**row, 'source': Path(source['path']).name, 'path': source['path']})
        checks = []
        for item in truth['extraction_checks']:
            text = ' '.join(row['text'] for row in passages if row['source'] == item['source'] and row['page'] == item['page'])
            checks.append({**item, 'found': normalized(item['expected']) in normalized(text)})
        queries = []
        for item in truth['retrieval_questions']:
            run = measured('search', vault, item['query'], '--json', '--limit', 10, '--max-bytes', 32768)
            result = json.loads(run['stdout'])
            hits = result['passages']
            reference_errors = 0
            for hit in hits:
                original = next((row for row in passages if row['id'] == hit['id']), None)
                match = re.fullmatch(r'\[\[([^\]|#]+)(?:#page=(\d+))?\|[^\]]*\]\] %%(.*?)%%', hit['citation'])
                expected_page = str(original['page']) if original and original['path'].lower().endswith('.pdf') else None
                if (not original or not match or match.group(1) != original['path'] or
                    match.group(2) != expected_page or match.group(3) != original['id'] or
                    hit['path'] != original['path'] or hit['page'] != original['page']):
                    reference_errors += 1
            def recall(k):
                count = 0
                for target in item['relevant']:
                    matching_ids = {row['id'] for row in passages if row['source'] == target['source']
                                    and row['page'] == target['page'] and normalized(target['quote']) in normalized(row['text'])}
                    count += bool(matching_ids.intersection(hit['id'] for hit in hits[:k]))
                return count / len(item['relevant'])
            queries.append({'id': item['id'], 'recall_at_5': recall(5), 'recall_at_10': recall(10),
                            'expected_relevant': len(item['relevant']), 'returned': len(hits),
                            'citation_reference_errors': reference_errors,
                            'truncated': result['truncated'], 'elapsed_ms': run['elapsed_ms'],
                            'peak_rss_kib': run['peak_rss_kib'], 'output_bytes': len(run['stdout'].encode()),
                            'output_tokens': None})
        try:
            revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            revision = None
        return {'fixture_sha256': hashes, 'engine_revision': revision, 'python': sys.version.split()[0],
                'evaluation_sha256': {name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
                                      for name in ('fixtures.py', 'ground_truth.json', 'run.py')},
                'platform': platform.platform(), 'pypdf_version': pypdf_version,
                'extractor': extractor, 'ingestion': {
                    'elapsed_ms': ingest['elapsed_ms'], 'peak_rss_kib': ingest['peak_rss_kib'],
                    'exit_code': ingest['returncode'],
                    'reported_file_failures': sum(line.startswith('FAILED') for line in ingest['stdout'].splitlines()),
                    'warnings': [line for line in ingest['stdout'].splitlines() if line.startswith('WARNING')],
                    'pages_without_text': {Path(info['path']).name: info['pages_without_text'] for info in registry.values() if info['pages_without_text']},
                    'failed_fidelity_checks': sum(not x['found'] for x in checks), 'checks': checks},
                'retrieval': {'search_calls': len(queries),
                              'citation_reference_errors': sum(q['citation_reference_errors'] for q in queries),
                              'recall_at_5_macro': statistics.mean(q['recall_at_5'] for q in queries),
                              'recall_at_10_macro': statistics.mean(q['recall_at_10'] for q in queries), 'queries': queries},
                'model_evaluation': 'pending; no agent or token usage measured'}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--worker':
        worker(sys.argv[2:])
        return
    parser = argparse.ArgumentParser()
    parser.add_argument('--extractor', choices=('basic', 'docling'), default='basic')
    parser.add_argument('--output', type=Path, help='write JSON here; default stdout')
    args = parser.parse_args()
    data = json.dumps(evaluate(args.extractor), indent=2, ensure_ascii=False) + '\n'
    if args.output:
        args.output.write_text(data, encoding='utf-8')
    else:
        print(data, end='')


if __name__ == '__main__':
    main()
