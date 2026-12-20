"""Measure search speed and output size on a generated vault.

    uv run --with pypdf --with pypandoc_binary python tests/measure.py [--engine other/andrea.py]

Use --engine to compare with an older copy. Times depend on the computer, so compare
only runs made on the same one. Characters are not tokens.
"""
import argparse
import json
import random
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
QUERY = "equivalent fractions denominator"
WORDS = ("number value example exercise result method figure table unit shape angle line "
         "point area volume ratio percent equation graph proof").split()


def run(engine, *args):
    start = time.perf_counter()
    r = subprocess.run([sys.executable, str(engine), *map(str, args)],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    return r.stdout, (time.perf_counter() - start) * 1000


def build(engine, vault, passages):
    rng = random.Random(1)
    run(engine, "init", vault, "--title", "T", "--subject", "S", "--audience", "A", "--language", "en")
    for f in range(20):
        lines = []
        for i in range(passages // 20):
            body = " ".join(rng.choice(WORDS) for _ in range(170))
            if i % 10 == 0:
                body = "Equivalent fractions share a value; compare each denominator. " + body
            lines.append(f"{f}.{i} {body}"[:1100])
        (vault / f"1-Materials/book{f:02d}.txt").write_text("\n".join(lines), encoding="utf-8")
    run(engine, "ingest", vault)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", type=Path, default=HERE / "engine/andrea.py")
    ap.add_argument("--repeat", type=int, default=15)
    a = ap.parse_args()
    has_json = "--json" in run(a.engine, "search", "--help")[0]
    for size in (2000, 20000):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "v"
            build(a.engine, vault, size)
            modes = {"text": []}
            if has_json:
                modes.update({"json": ["--json"], "json, 3000 max": ["--json", "--max-chars", "3000"]})
            for mode, extra in modes.items():
                times = [run(a.engine, "search", vault, QUERY, *extra)[1] for _ in range(a.repeat)]
                out = run(a.engine, "search", vault, QUERY, *extra)[0]
                if extra:
                    ids = [r["passage_id"] for r in json.loads(out)["results"]]
                else:
                    ids = re.findall(r"^S-\S+$", out, re.M)
                read = run(a.engine, "read", vault, *ids, *extra)[0]
                got = json.loads(read)["returned"] if extra else read.count("--- S-")
                print(f"{size} passages | {mode:14} | search {statistics.median(times):.0f} ms, "
                      f"{len(ids)} results, {len(out)} chars | read {got} passages, {len(read)} chars")


if __name__ == "__main__":
    main()
